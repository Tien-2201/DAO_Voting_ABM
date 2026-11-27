"""Metrics computed for participating observed voting-power holders."""
import math


def calculate_voting_power_metrics(votes):
    vals = sorted([float(v["voting_power"]) for v in votes if v.get("participated", True) and v.get("voting_power") is not None], reverse=True)
    n, total = len(vals), sum(vals)
    if n == 0 or total <= 0:
        return {"participant_count": n, "total_voting_power": 0.0, "hhi": None, "gini": None,
                "effective_voters": None, "largest_holder_share": None, "top1_share": None, "top5_share": None, "top10_share": None}
    shares = [v/total for v in vals]; hhi = sum(x*x for x in shares)
    ascending = sorted(vals); weighted = sum((i+1)*v for i,v in enumerate(ascending))
    gini = max(0.0, min(1.0, 2*weighted/(n*total) - (n+1)/n)) if n > 1 else 0.0
    def top_percent(p):
        k = max(1, math.ceil(n*p/100)); return sum(vals[:k])/total
    return {"participant_count": n, "total_voting_power": total, "hhi": hhi, "gini": gini,
            "effective_voters": 1/hhi if hhi else None, "largest_holder_share": shares[0],
            "top1_share": top_percent(1), "top5_share": top_percent(5), "top10_share": top_percent(10)}


def calculate_participation_metrics(result):
    observed = int(result["agents_with_observed_vp"]); count = int(result["participated_count"])
    return {"total_agents": result["total_agents"], "agents_with_observed_vp": observed,
            "participated_count": count, "nonparticipated_count": result["nonparticipated_count"],
            "participation_rate": count/observed if observed else 0.0}


def calculate_choice_metrics(result):
    total_votes, total_vp = result["participated_count"], result["total_participating_vp"]
    return {choice: {"vote_count": data["vote_count"], "vote_share": data["vote_count"]/total_votes if total_votes else 0.0,
                     "total_voting_power": data["total_voting_power"], "voting_power_share": data["total_voting_power"]/total_vp if total_vp else 0.0}
            for choice, data in result["choice_results"].items()}


def calculate_all_metrics(result):
    return {"participation": calculate_participation_metrics(result), "voting_power": calculate_voting_power_metrics(result["votes"]),
            "choices": calculate_choice_metrics(result)}
