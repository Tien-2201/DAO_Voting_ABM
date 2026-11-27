"""Synthetic population and research scenario utilities."""
import numpy as np
import pandas as pd


def generate_synthetic_agents(population_size=1000, vp_distribution="skewed", concentration=0.5,
                            participation_mean=0.4, participation_inequality=0.4, groups=3, seed=42):
    if not 10 <= int(population_size) <= 100000: raise ValueError("Population size must be 10–100,000.")
    if not 0 <= concentration <= 1 or not 0 <= participation_mean <= 1 or not 0 <= participation_inequality <= 1:
        raise ValueError("Parameters must be within [0,1].")
    if not 1 <= int(groups) <= 10: raise ValueError("Groups must be between 1 and 10.")
    rng = np.random.default_rng(seed); n = int(population_size)
    if vp_distribution == "uniform": raw = rng.uniform(1, 2, n)
    elif vp_distribution == "skewed": raw = rng.lognormal(0, 1.2, n)
    elif vp_distribution == "power-law-like": raw = rng.pareto(1.8, n) + 1
    else: raise ValueError("Unknown Voting Power distribution.")
    # A tunable whale component: mix a fraction of the VP with one concentrated holder.
    shares = raw / raw.sum() * (1 - concentration)
    shares[0] += concentration
    vp = shares * 1_000_000
    group_ids = rng.integers(0, groups, n)
    group_effects = np.linspace(-participation_inequality, participation_inequality, groups) if groups > 1 else np.array([0.0])
    propensity = np.clip(participation_mean + group_effects[group_ids] * 0.5, 0, 1)
    return pd.DataFrame({"agent_id": [f"SYN-{i+1:06d}" for i in range(n)], "voter": [f"synthetic_wallet_{i+1}" for i in range(n)],
                       "participation_group": [f"Group {g+1}" for g in group_ids], "participation_propensity": propensity,
                       "participation_source": "assumed_synthetic", "voting_power": vp})


def apply_scenario(base, scenario):
    """Return a changed population for scenario experiments (A-E)."""
    d = base.copy()
    if scenario == "Baseline": return d
    if scenario == "Voting Power Concentration":
        total = d.voting_power.sum(); d.voting_power *= 0.65; d.loc[d.index[0], "voting_power"] += total * 0.35
    elif scenario == "Participation Inequality":
        groups = d.participation_group.unique(); center = d.participation_propensity.mean()
        for i, group in enumerate(groups):
            d.loc[d.participation_group == group, "participation_propensity"] = np.clip(center + (i-(len(groups)-1)/2)*0.2, 0, 1)
    elif scenario == "Community Growth":
        extra = d.sample(n=min(len(d), max(1, len(d)//2)), replace=True, random_state=17).copy()
        extra["agent_id"] = [f"GROW-{i:06d}" for i in range(len(extra))]
        extra["voter"] = extra.agent_id; d = pd.concat([d, extra], ignore_index=True)
    elif scenario == "Combined Shock":
        total = d.voting_power.sum(); d.voting_power *= 0.65; d.loc[d.index[0], "voting_power"] += total*0.35
        d.loc[d.index[0], "participation_propensity"] = 0.05
    else: raise ValueError(f"Unsupported scenario: {scenario}")
    return d


def summarize_voting_power_array(vp):
    """Vectorized participant concentration summary for synthetic runs."""
    vp = np.asarray(vp, dtype=float)
    vp = vp[np.isfinite(vp) & (vp > 0)]
    n = int(vp.size); total = float(vp.sum())
    if n == 0 or total <= 0:
        return {"participant_count": n, "total_voting_power": 0.0, "hhi": None, "gini": None,
                "effective_voters": None, "largest_holder_share": None, "top1_share": None, "top5_share": None, "top10_share": None}
    sorted_vp = np.sort(vp)[::-1]; shares = sorted_vp / total; hhi = float(np.square(shares).sum())
    asc = np.sort(vp); weighted = float(np.arange(1,n+1).dot(asc))
    gini = max(0.0, min(1.0, 2*weighted/(n*total)-(n+1)/n)) if n > 1 else 0.0
    def top(pct): return float(sorted_vp[:max(1,int(np.ceil(n*pct/100)))].sum()/total)
    return {"participant_count": n, "total_voting_power": total, "hhi": hhi, "gini": gini,
            "effective_voters": float(1/hhi) if hhi else None, "largest_holder_share": float(shares[0]),
            "top1_share": top(1), "top5_share": top(5), "top10_share": top(10)}


def run_synthetic_monte_carlo(population, runs=10, seed=42):
    """Vectorized stochastic participation runs for a synthetic population."""
    if int(runs) < 1 or int(runs) > 1000: raise ValueError("Runs must be in [1, 1000].")
    vp = population.voting_power.to_numpy(float); propensity = np.clip(population.participation_propensity.to_numpy(float), 0, 1)
    rng = np.random.default_rng(seed); records=[]
    for run in range(int(runs)):
        participating = rng.random(len(population)) < propensity
        metrics = summarize_voting_power_array(vp[participating])
        records.append({"run":run+1,"seed":int(seed)+run,"agents":len(population),"participating":int(participating.sum()),
                       "participation_rate":float(participating.mean()),"participating_vp":float(vp[participating].sum()),
                       "participating_vp_share":float(vp[participating].sum()/vp.sum()) if vp.sum() else 0,
                       **{k:metrics[k] for k in ["hhi","gini","effective_voters","largest_holder_share","top1_share","top5_share","top10_share"]}})
    return pd.DataFrame(records)


def save_synthetic_results(results, population, config):
    import json
    from src.utils import ensure_results_dir, utc_timestamp_slug
    directory=ensure_results_dir(); stem=f"synthetic_{utc_timestamp_slug()}"
    results.to_csv(directory/f"{stem}_runs.csv",index=False,encoding="utf-8-sig")
    population.to_csv(directory/f"{stem}_agents.csv",index=False,encoding="utf-8-sig")
    with open(directory/f"{stem}_config.json","w",encoding="utf-8") as f: json.dump(config,f,indent=2,ensure_ascii=False,default=str)
    return [str(directory/f"{stem}_runs.csv"),str(directory/f"{stem}_agents.csv"),str(directory/f"{stem}_config.json")]


def save_scenario_sweep(results):
    from src.utils import ensure_results_dir, utc_timestamp_slug
    directory=ensure_results_dir(); path=directory/f"synthetic_sweep_{utc_timestamp_slug()}.csv"
    results.to_csv(path,index=False,encoding="utf-8-sig")
    return str(path)
