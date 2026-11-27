"""Reusable simulation runner for real and synthetic DAO populations."""
import copy
import pandas as pd
from src.agents import Agent
from src.metrics import calculate_all_metrics
from src.model import DAOModel
from src.environment import DAOEnvironment



def run_multiple_proposals(agent_profiles, processed_proposals, proposal_ids, runs=1, seed=42):
    """Run each proposal independently; continue collecting results if one fails."""
    records, failures = [], []
    for p_index, pid in enumerate(proposal_ids):
        for run_index in range(int(runs)):
            try:
                agents = [Agent(row) for row in agent_profiles.to_dict("records")]
                env = DAOEnvironment(processed_proposals)
                model = DAOModel(agents, env, random_seed=seed + p_index*1000 + run_index)
                result = model.run_proposal(pid)
                metrics = calculate_all_metrics(result)
                records.append({"proposal_id": result["proposal_id"], "title": result["title"], "run": run_index+1,
                               "seed": result["random_seed"], **metrics["participation"], **metrics["voting_power"]})
            except Exception as exc:
                failures.append({"proposal_id": str(pid), "run": run_index+1, "error": str(exc)})
    return pd.DataFrame(records), failures


def save_real_result(result, metrics):
    """Persist a single real-data simulation in data/results with metadata."""
    import json
    from src.utils import ensure_results_dir, utc_timestamp_slug
    directory=ensure_results_dir(); stamp=utc_timestamp_slug()
    stem=f"real_{str(result['proposal_id'])[:12]}_{stamp}"
    with open(directory/f"{stem}.json","w",encoding="utf-8") as f:
        json.dump({"simulation":result,"metrics":metrics},f,indent=2,ensure_ascii=False,default=str)
    pd.DataFrame(result.get("votes",[])).to_csv(directory/f"{stem}_votes.csv",index=False,encoding="utf-8-sig")
    pd.DataFrame([{"proposal_id":result.get("proposal_id"),"title":result.get("title"),"seed":result.get("random_seed"),
                  **metrics.get("participation",{}),**metrics.get("voting_power",{})}]).to_csv(directory/f"{stem}_metrics.csv",index=False,encoding="utf-8-sig")
    return [str(directory/f"{stem}.json"),str(directory/f"{stem}_votes.csv"),str(directory/f"{stem}_metrics.csv")]


def save_batch_results(results, failures=None):
    import json
    from src.utils import ensure_results_dir, utc_timestamp_slug
    directory=ensure_results_dir(); stamp=utc_timestamp_slug(); stem=f"real_batch_{stamp}"
    results.to_csv(directory/f"{stem}.csv",index=False,encoding="utf-8-sig")
    if failures:
        with open(directory/f"{stem}_failures.json","w",encoding="utf-8") as f: json.dump(failures,f,indent=2,ensure_ascii=False)
    return str(directory/f"{stem}.csv")
