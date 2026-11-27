"""Snapshot fetcher test using a fake API built from the bundled sample (no network)."""
import json
import pandas as pd
from src import data_loader, data_fetcher as F

B = data_loader.PROJECT_ROOT / "data" / "bundled_sample"


def _fake_api():
    props = pd.read_csv(B / "proposals_enriched.csv")
    votes = pd.read_csv(B / "votes.csv")

    def query(q, v):
        if "proposals(" in q:
            rows = [{"id": r.proposal_id, "title": r.title, "choices": json.loads(r.choices), "start": int(r.start),
                     "end": int(r.end), "state": r.state, "votes": int(r.votes_count), "scores": json.loads(r.scores),
                     "scores_total": r.scores_total, "scores_by_strategy": json.loads(r.scores_by_strategy),
                     "snapshot": r.snapshot, "network": "1", "strategies": json.loads(r.strategies),
                     "space": {"id": r.space_id}} for r in props.iloc[v["skip"]:v["skip"] + v["first"]].itertuples()]
            return {"proposals": rows}
        d = votes[(votes.proposal_id == v["proposal"]) & (votes.created >= v["created_gte"])].sort_values("created").head(v["first"])
        conv = lambda c: int(c) if str(c).isdigit() else json.loads(c)
        return {"votes": [{"id": r.vote_id, "voter": r.voter, "vp": r.voting_power, "vp_by_strategy": json.loads(r.vp_by_strategy),
                           "choice": conv(r.choice), "created": int(r.created), "vp_state": r.vp_state} for r in d.itertuples()]}
    return query


def test_fetch_reproduces_bundled_sample_and_is_atomic(tmp_path, monkeypatch):
    monkeypatch.setattr(data_loader, "DATA_DIR", tmp_path / "uni")
    summary = F.fetch_and_save(query_fn=_fake_api())
    assert (summary["proposal_rows"], summary["vote_rows"], summary["unique_voters"]) == (20, 4279, 836)
    assert F.core_files_present()
    a = pd.read_csv(tmp_path / "uni" / "agent_profiles.csv").sort_values("voter").reset_index(drop=True)
    b = pd.read_csv(B / "agent_profiles.csv").sort_values("voter").reset_index(drop=True)
    assert list(a.columns) == list(b.columns)
    assert (a.participation_group == b.participation_group).all()
    assert abs(a.avg_rank_score - b.avg_rank_score).max() < 1e-9

    def boom(q, v):
        raise RuntimeError("network down")
    before = {p.name: p.stat().st_mtime_ns for p in (tmp_path / "uni").iterdir()}
    try:
        F.fetch_and_save(query_fn=boom)
        assert False
    except RuntimeError:
        pass
    assert before == {p.name: p.stat().st_mtime_ns for p in (tmp_path / "uni").iterdir()}


def test_build_tables_drops_zero_vp_and_duplicates():
    props = [{"id": "p", "title": "t", "choices": ["A", "B"], "start": 1, "end": 2, "state": "closed", "votes": 4,
              "scores": [], "strategies": [], "space": {"id": "x"}}]
    votes = {"p": [{"id": "a", "voter": "0xAA", "vp": 0, "choice": 1, "created": 1},
                   {"id": "b", "voter": "0xBB", "vp": 5, "choice": {"1": 1}, "created": 2},
                   {"id": "c", "voter": "0xbb", "vp": 6, "choice": 1, "created": 3}]}
    tables, summary = F.build_tables(props, votes)
    assert len(tables["votes"]) == 1 and tables["votes"].voting_power.iloc[0] == 6.0
    assert summary["source"]["dropped_votes_nonpositive_or_invalid_vp"] == 1
    assert summary["source"]["dropped_duplicate_votes"] == 1
