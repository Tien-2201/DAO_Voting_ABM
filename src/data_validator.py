"""Data quality checks for DAO governance datasets."""
import pandas as pd
import numpy as np
import re


def check_required_columns(df: pd.DataFrame, required_columns: list, table_name: str) -> list:
    missing = [c for c in required_columns if c not in df.columns]
    return [f"{table_name}: Missing columns {missing}"] if missing else []


def check_missing_values(df: pd.DataFrame, table_name: str) -> list:
    return [f"{table_name}: Column '{c}' has {int(n)} missing values" for c, n in df.isna().sum().items() if n]



def check_duplicate_values(df: pd.DataFrame, column: str, table_name: str) -> list:
    if column not in df.columns: return [f"{table_name}: column '{column}' not found"]
    n = int(df[column].duplicated().sum())
    return [f"{table_name}: Column '{column}' has {n} duplicate values"] if n else []


def check_positive_values(df: pd.DataFrame, column: str, table_name: str) -> list:
    if column not in df.columns: return [f"{table_name}: column '{column}' not found"]
    numeric = pd.to_numeric(df[column], errors="coerce")
    bad = int((numeric.isna() | ~np.isfinite(numeric) | (numeric <= 0)).sum())
    return [f"{table_name}: Column '{column}' has {bad} invalid/non-positive values"] if bad else []


def validate_dataset(dataset: dict) -> dict:
    """Return a categorized quality report; missing required columns are errors."""
    report = {"errors": [], "warnings": [], "info": []}
    specs = {"votes": ["dao_id", "proposal_id", "vote_id", "voter", "voting_power", "choice", "created"],
             "proposals": ["dao_id", "proposal_id", "title", "choices", "start", "end"],
             "agent_profiles": ["voter"]}
    for table, required in specs.items():
        df = dataset.get(table)
        if df is None:
            report["errors"].append(f"Missing table: {table}"); continue
        if df.empty: report["warnings"].append(f"{table}: table is empty")
        missing_cols = [c for c in required if c not in df.columns]
        if missing_cols:
            report["errors"].append(f"{table}: missing required columns {missing_cols}")
            continue
        report["warnings"].extend(check_missing_values(df, table))
        idcol = "vote_id" if table == "votes" else ("proposal_id" if table == "proposals" else "voter")
        dup = int(df[idcol].duplicated().sum())
        if dup: report["warnings"].append(f"{table}: {dup} duplicate {idcol} values")
    votes = dataset.get("votes")
    proposals = dataset.get("proposals")
    profiles = dataset.get("agent_profiles")
    wallet_pattern = re.compile(r"^0x[0-9a-fA-F]{40}$")
    proposal_pattern = re.compile(r"^0x[0-9a-fA-F]{64}$")
    if votes is not None:
        if "voter" in votes.columns:
            malformed_wallets = int((~votes["voter"].astype(str).str.match(wallet_pattern)).sum())
            if malformed_wallets: report["warnings"].append(f"votes: {malformed_wallets} malformed Ethereum wallet addresses")
        if "proposal_id" in votes.columns:
            malformed_ids = int((~votes["proposal_id"].astype(str).str.match(proposal_pattern)).sum())
            if malformed_ids: report["warnings"].append(f"votes: {malformed_ids} malformed Proposal IDs")
    if proposals is not None:
        if "proposal_id" in proposals.columns:
            malformed_ids = int((~proposals["proposal_id"].astype(str).str.match(proposal_pattern)).sum())
            if malformed_ids: report["warnings"].append(f"proposals: {malformed_ids} malformed Proposal IDs")
        if votes is not None and "proposal_id" in votes.columns and "proposal_id" in proposals.columns:
            unmatched = int((~votes["proposal_id"].isin(proposals["proposal_id"])).sum())
            if unmatched: report["warnings"].append(f"votes: {unmatched} rows refer to Proposal IDs absent from proposals table")
    if profiles is not None and votes is not None and "voter" in profiles.columns and "voter" in votes.columns:
        absent = int((~profiles["voter"].isin(votes["voter"])).sum())
        if absent: report["warnings"].append(f"agent_profiles: {absent} wallets are not found in votes table")
    if votes is not None and {"voting_power","proposal_id","voter","choice","created"}.issubset(votes.columns):
        vp = pd.to_numeric(votes.voting_power, errors="coerce")
        invalid = int((vp.isna() | ~np.isfinite(vp) | (vp <= 0)).sum())
        if invalid: report["errors"].append(f"votes: {invalid} invalid Voting Power values (must be finite and > 0)")
        invalid_time = int(pd.to_numeric(votes.created, errors="coerce").isna().sum())
        if invalid_time: report["warnings"].append(f"votes: {invalid_time} invalid timestamps")
        # Snapshot can store scalar choice codes or JSON maps for ranked/multi-choice votes.
        scalar_choices = pd.to_numeric(votes["choice"], errors="coerce")
        proposal_choice_count = {}
        if proposals is not None and {"proposal_id","choices"}.issubset(proposals.columns):
            for _, prow in proposals.iterrows():
                try:
                    import json
                    parsed = prow["choices"] if isinstance(prow["choices"], list) else json.loads(prow["choices"])
                    proposal_choice_count[str(prow["proposal_id"])] = len(parsed) if isinstance(parsed, list) else None
                except Exception:
                    proposal_choice_count[str(prow["proposal_id"])] = None
        invalid_choice_count = 0; ranked_choice_count = 0; out_of_range = 0
        for idx, row in votes.iterrows():
            value = row["choice"]
            numeric = scalar_choices.loc[idx]
            max_choices = proposal_choice_count.get(str(row["proposal_id"]))
            if pd.notna(numeric):
                if numeric < 1 or numeric % 1 != 0 or (max_choices is not None and numeric > max_choices):
                    invalid_choice_count += 1
            else:
                try:
                    import json
                    parsed = json.loads(value) if isinstance(value, str) else value
                    if isinstance(parsed, dict) and parsed:
                        keys = [int(k) for k in parsed.keys()]
                        vals = [float(v) for v in parsed.values()]
                        valid_map = all(k >= 1 and (max_choices is None or k <= max_choices) for k in keys) and all(np.isfinite(v) and v >= 0 for v in vals)
                        if valid_map: ranked_choice_count += 1
                        else: invalid_choice_count += 1
                    else: invalid_choice_count += 1
                except Exception: invalid_choice_count += 1
        if invalid_choice_count: report["warnings"].append(f"votes: {invalid_choice_count} choice records malformed or outside proposal choice range")
        if ranked_choice_count: report["info"].append(f"votes: {ranked_choice_count} structured JSON choice-map records retained (not collapsed to one choice)")
        report["info"].append(f"Observed vote rows: {len(votes):,}; unique wallets: {votes.voter.nunique():,}; proposals in vote table: {votes.proposal_id.nunique():,}")
    return report
