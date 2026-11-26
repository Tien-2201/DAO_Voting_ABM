
def calculate_voting_power_metrics(votes):
    """
    Tính các chỉ số tập trung Voting Power
    trên nhóm Agent thực sự tham gia bỏ phiếu.
    """

    voting_powers = sorted(
        [
            float(vote["voting_power"])
            for vote in votes
        ],
        reverse=True
    )

    total_vp = sum(voting_powers)
    agent_count = len(voting_powers)

    if agent_count == 0 or total_vp <= 0:
        return {
            "participant_count": agent_count,
            "total_voting_power": 0.0,
            "hhi": None,
            "gini": None,
            "effective_voters": None,
            "top1_share": None,
            "top5_share": None,
            "top10_share": None
        }

    # 1. Tỷ trọng Voting Power của từng Agent
    shares = [
        vp / total_vp
        for vp in voting_powers
    ]

    # 2. HHI
    hhi = sum(share ** 2 for share in shares)

    # 3. Gini
    ascending_vp = sorted(voting_powers)

    weighted_sum = sum(
        (index + 1) * vp
        for index, vp in enumerate(ascending_vp)
    )

    gini = (
        2 * weighted_sum / (agent_count * total_vp)
        - (agent_count + 1) / agent_count
    )

    # 4. Effective Voters
    effective_voters = 1 / hhi

    # 5. Top 1%, 5 và 10 Agent theo tỷ trọng VP
    top1_share = sum(voting_powers[:1]) / total_vp
    top5_share = sum(voting_powers[:5]) / total_vp
    top10_share = sum(voting_powers[:10]) / total_vp

    return {
        "participant_count": agent_count,
        "total_voting_power": total_vp,
        "hhi": hhi,
        "gini": gini,
        "effective_voters": effective_voters,
        "top1_share": top1_share,
        "top5_share": top5_share,
        "top10_share": top10_share
    }


def calculate_participation_metrics(result):
    """
    Tính các chỉ số tham gia bỏ phiếu.
    """

    observed_agents = result["agents_with_observed_vp"]
    participated = result["participated_count"]

    if observed_agents > 0:
        participation_rate = participated / observed_agents
    else:
        participation_rate = 0.0

    return {
        "total_agents": result["total_agents"],
        "agents_with_observed_vp": observed_agents,
        "participated_count": participated,
        "nonparticipated_count": result["nonparticipated_count"],
        "participation_rate": participation_rate
    }


def calculate_choice_metrics(result):
    """
    Tính tỷ lệ số phiếu và Voting Power theo từng lựa chọn.
    """

    total_votes = result["participated_count"]
    total_vp = result["total_participating_vp"]

    choice_metrics = {}

    for choice, data in result["choice_results"].items():

        vote_count = data["vote_count"]
        choice_vp = data["total_voting_power"]

        vote_share = (
            vote_count / total_votes
            if total_votes > 0
            else 0.0
        )

        vp_share = (
            choice_vp / total_vp
            if total_vp > 0
            else 0.0
        )

        choice_metrics[choice] = {
            "vote_count": vote_count,
            "vote_share": vote_share,
            "total_voting_power": choice_vp,
            "voting_power_share": vp_share
        }

    return choice_metrics


def calculate_all_metrics(result):
    """
    Tổng hợp toàn bộ chỉ số của một lượt mô phỏng.
    """

    return {
        "participation": calculate_participation_metrics(result),
        "voting_power": calculate_voting_power_metrics(
            result["votes"]
        ),
        "choices": calculate_choice_metrics(result)
    }
