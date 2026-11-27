"""Download Uniswap Governance data from Snapshot and save it where the app reads it.

Output files (same schema the rest of the project already uses), written to
``data_loader.DATA_DIR`` (= ``data/real/uniswap_governance/``):

- proposals.csv, votes.csv, agent_profiles.csv, inspection_summary.json   (core)
- proposals_enriched.csv                                                  (optional)

Nothing in the data directory is touched unless the whole download succeeded.
"""
import json
import math
import os
import shutil
import tempfile
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from src import data_loader
from src.snapshot_client import graphql_query, DEFAULT_ENDPOINT

SPACE_ID = "uniswapgovernance.eth"
DEFAULT_PROPOSAL_COUNT = 20
VOTES_PAGE_SIZE = 1000
RARE_MAX, ACTIVE_MIN = 0.25, 0.75          # same thresholds as src/calibration.py

CORE_FILES = ["proposals.csv", "votes.csv", "agent_profiles.csv", "inspection_summary.json"]
# Derived tables of the old bundled snapshot; they would be stale after a refresh.
STALE_OPTIONAL_FILES = ["proposal_concentration.csv", "agent_rank_stability.csv", "agent_top10_persistence.csv",
                        "proposal_strategy_check.csv", "vote_score_validation.csv"]

BUNDLED_DIR = data_loader.PROJECT_ROOT / "data" / "bundled_sample"

PROPOSALS_QUERY = """
query Proposals($space: String!, $first: Int!, $skip: Int!) {
  proposals(first: $first, skip: $skip,
            where: {space: $space, state: "closed"},
            orderBy: "created", orderDirection: desc) {
    id title choices start end state votes scores scores_total scores_by_strategy
    snapshot network strategies { name network params } space { id }
  }
}"""

VOTES_QUERY = """
query Votes($proposal: String!, $first: Int!, $created_gte: Int!) {
  votes(first: $first, skip: 0,
        where: {proposal: $proposal, created_gte: $created_gte},
        orderBy: "created", orderDirection: asc) {
    id voter vp vp_by_strategy choice created vp_state
  }
}"""


# --------------------------------------------------------------------------- API calls
def fetch_proposals(space=SPACE_ID, count=DEFAULT_PROPOSAL_COUNT, query_fn=graphql_query):
    """Return the ``count`` most recent closed proposals of a Snapshot space."""
    out, skip = [], 0
    while len(out) < count:
        page = min(100, count - len(out))
        data = query_fn(PROPOSALS_QUERY, {"space": space, "first": page, "skip": skip})
        batch = data.get("proposals") or []
        out.extend(batch)
        if len(batch) < page:
            break
        skip += page
    return out[:count]


def fetch_votes(proposal_id, query_fn=graphql_query, page_size=VOTES_PAGE_SIZE):
    """Return every vote of one proposal (cursor on ``created`` to avoid Snapshot's skip limit)."""
    votes, seen, cursor = [], set(), 0
    while True:
        data = query_fn(VOTES_QUERY, {"proposal": proposal_id, "first": page_size, "created_gte": cursor})
        batch = data.get("votes") or []
        new = [v for v in batch if v["id"] not in seen]
        for v in new:
            seen.add(v["id"])
        votes.extend(new)
        if len(batch) < page_size or not new:
            break
        cursor = max(int(v["created"]) for v in batch)
    return votes


# --------------------------------------------------------------------------- table building
def _json(value):
    return json.dumps(value, ensure_ascii=False)


def _choice_to_text(choice):
    """Scalar choice -> '1'; ranked / weighted choice (dict/list) -> JSON string."""
    if isinstance(choice, (dict, list)):
        return _json(choice)
    if isinstance(choice, float) and choice.is_integer():
        choice = int(choice)
    return str(choice)


def build_agent_profiles(votes, n_proposals):
    """Wallet-level summary identical to the schema of the original agent_profiles.csv."""
    v = votes.copy()
    v["_key"] = v["voter"].str.lower()
    grp = v.groupby("proposal_id")["voting_power"]
    v["share"] = v["voting_power"] / grp.transform("sum")
    n = grp.transform("count")
    rank = grp.rank(ascending=False, method="average")
    v["rank_score"] = np.where(n > 1, 1 - (rank - 1) / (n - 1).clip(lower=1), 1.0)
    agg = v.groupby("_key").agg(
        voter=("voter", "first"), proposal_count=("proposal_id", "nunique"),
        avg_vp=("voting_power", "mean"), median_vp=("voting_power", "median"),
        avg_vp_share=("share", "mean"), median_vp_share=("share", "median"), max_vp_share=("share", "max"),
        avg_rank_score=("rank_score", "mean"), median_rank_score=("rank_score", "median"),
    ).reset_index(drop=True)
    agg["observed_participation_rate"] = agg["proposal_count"] / max(1, int(n_proposals))
    agg["participation_group"] = np.select(
        [agg["observed_participation_rate"] <= RARE_MAX, agg["observed_participation_rate"] < ACTIVE_MIN],
        ["Rare", "Occasional"], default="Active")
    return agg.sort_values("voter").reset_index(drop=True)


def build_tables(raw_proposals, votes_by_proposal, space=SPACE_ID):
    """Convert raw API payloads into the project's CSV tables and a summary dict."""
    prop_rows, enriched_rows, vote_rows = [], [], []
    dropped_invalid_vp = dropped_duplicates = 0

    for p in raw_proposals:
        pid = p["id"]
        rows = []
        for v in votes_by_proposal.get(pid, []):
            try:
                vp = float(v["vp"])
            except (TypeError, ValueError):
                vp = float("nan")
            if not math.isfinite(vp) or vp <= 0:        # zero/invalid VP is not an observation of power
                dropped_invalid_vp += 1
                continue
            rows.append({"dao_id": space, "proposal_id": pid, "vote_id": v["id"], "voter": v["voter"],
                         "voting_power": vp, "vp_by_strategy": _json(v.get("vp_by_strategy") or []),
                         "choice": _choice_to_text(v.get("choice")), "created": int(v["created"]),
                         "vp_state": v.get("vp_state") or ""})
        # one vote per wallet per proposal: keep the latest
        before = len(rows)
        latest = {}
        for r in sorted(rows, key=lambda r: r["created"]):
            latest[r["voter"].lower()] = r
        rows = list(latest.values())
        dropped_duplicates += before - len(rows)
        vote_rows.extend(rows)

        base = {"dao_id": space, "proposal_id": pid, "title": p.get("title"), "choices": _json(p.get("choices") or []),
                "start": p.get("start"), "end": p.get("end"), "state": p.get("state"),
                "votes_count": len(rows), "scores": _json(p.get("scores") or [])}
        prop_rows.append(base)
        enriched_rows.append({**base, "snapshot_votes_count": p.get("votes"), "snapshot": p.get("snapshot"),
                              "network": p.get("network"), "strategies": _json(p.get("strategies") or []),
                              "scores_by_strategy": _json(p.get("scores_by_strategy") or []),
                              "scores_total": p.get("scores_total"), "space_id": (p.get("space") or {}).get("id", space)})

    proposals = pd.DataFrame(prop_rows)
    votes = pd.DataFrame(vote_rows)
    if proposals.empty:
        raise RuntimeError(f"Snapshot returned no closed proposals for space '{space}'.")
    if votes.empty:
        raise RuntimeError("Snapshot returned no usable votes for the selected proposals.")
    profiles = build_agent_profiles(votes, len(proposals))

    vp = votes["voting_power"]
    summary = {
        "proposal_rows": int(len(proposals)), "vote_rows": int(len(votes)),
        "unique_voters": int(votes["voter"].str.lower().nunique()),
        "unique_proposals_with_votes": int(votes["proposal_id"].nunique()),
        "vp_min": float(vp.min()), "vp_max": float(vp.max()), "vp_mean": float(vp.mean()), "vp_median": float(vp.median()),
        "missing_by_column": {c: int(votes[c].isna().sum()) for c in votes.columns},
        "source": {"provider": "Snapshot Hub GraphQL", "endpoint": DEFAULT_ENDPOINT, "space": space,
                   "proposal_filter": "most recent closed proposals",
                   "fetched_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "dropped_votes_nonpositive_or_invalid_vp": int(dropped_invalid_vp),
                   "dropped_duplicate_votes": int(dropped_duplicates)},
    }
    return {"proposals": proposals, "votes": votes, "agent_profiles": profiles,
            "proposals_enriched": pd.DataFrame(enriched_rows)}, summary


# --------------------------------------------------------------------------- saving
def save_dataset(tables, summary, target_dir=None):
    """Write all files into a temp folder first, then move them into place (all-or-nothing)."""
    target = target_dir or data_loader.DATA_DIR
    os.makedirs(target, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".fetch_", dir=target)
    try:
        for name, df in tables.items():
            df.to_csv(os.path.join(tmp, f"{name}.csv"), index=False, encoding="utf-8-sig")
        with open(os.path.join(tmp, "inspection_summary.json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        for name in os.listdir(tmp):
            os.replace(os.path.join(tmp, name), os.path.join(target, name))
        for stale in STALE_OPTIONAL_FILES:
            path = os.path.join(target, stale)
            if os.path.exists(path):
                os.remove(path)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return str(target)


def fetch_and_save(space=SPACE_ID, proposal_count=DEFAULT_PROPOSAL_COUNT, progress=None, query_fn=graphql_query):
    """Download proposals + votes from Snapshot and store them in the data folder."""
    def report(frac, msg):
        if progress:
            progress(float(frac), msg)

    report(0.0, f"Đang lấy danh sách proposal của {space} ...")
    proposals = fetch_proposals(space, int(proposal_count), query_fn)
    if not proposals:
        raise RuntimeError(f"Không tìm thấy proposal đã đóng nào cho space '{space}'.")
    votes_by_proposal = {}
    for i, p in enumerate(proposals, 1):
        report(0.05 + 0.85 * (i - 1) / len(proposals), f"Đang tải votes {i}/{len(proposals)}: {str(p.get('title'))[:60]}")
        votes_by_proposal[p["id"]] = fetch_votes(p["id"], query_fn)
    report(0.92, "Đang xử lý và tính hồ sơ ví ...")
    tables, summary = build_tables(proposals, votes_by_proposal, space)
    report(0.97, "Đang lưu vào thư mục dữ liệu ...")
    save_dataset(tables, summary)
    report(1.0, f"Hoàn tất: {summary['proposal_rows']} proposal, {summary['vote_rows']:,} votes, "
                f"{summary['unique_voters']:,} ví.")
    return summary


# --------------------------------------------------------------------------- helpers for the app
def core_files_present():
    return all((data_loader.DATA_DIR / name).exists() for name in CORE_FILES)


def use_bundled_sample():
    """Offline fallback: copy the sample dataset shipped with the project into the data folder."""
    if not BUNDLED_DIR.exists():
        raise FileNotFoundError(f"Không có dữ liệu mẫu tại {BUNDLED_DIR}")
    data_loader.DATA_DIR.mkdir(parents=True, exist_ok=True)
    for f in BUNDLED_DIR.iterdir():
        if f.is_file() and f.name != ".gitkeep":
            shutil.copy2(f, data_loader.DATA_DIR / f.name)


def read_source_info():
    """Return the 'source' block of inspection_summary.json (or {} if unknown)."""
    try:
        with open(data_loader.DATA_DIR / "inspection_summary.json", encoding="utf-8") as f:
            return json.load(f).get("source", {})
    except Exception:
        return {}
