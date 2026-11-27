
import pandas as pd


def build_agent_profiles(
    processed_dataset,
    calibrated_agents=None
):
    """
    Xây dựng hồ sơ Agent cho ABM.

    Kết hợp:
    - Thông tin Agent đã chuẩn hóa.
    - Kết quả Calibration Participation.
    - Lịch sử Voting Power theo từng Proposal.
    """

    votes = processed_dataset["votes"].copy()
    profiles = processed_dataset["agents"].copy()

    # 1. Tạo bảng tra cứu hồ sơ Agent
    profile_lookup = {}

    for _, row in profiles.iterrows():
        agent_id = row["voter_norm"]
        profile_lookup[agent_id] = row.to_dict()

    # 2. Kết hợp kết quả Calibration nếu được cung cấp
    if calibrated_agents is not None:

        calibration_lookup = {}

        for _, row in calibrated_agents.iterrows():
            agent_id = row["voter_norm"]
            calibration_lookup[agent_id] = row.to_dict()

        for agent_id, profile in profile_lookup.items():

            calibrated = calibration_lookup.get(
                agent_id, {}
            )

            profile["observed_participation_rate"] = (
                calibrated.get(
                    "observed_participation_rate",
                    profile.get("observed_participation_rate")
                )
            )

            profile["participation_propensity"] = (
                calibrated.get("participation_propensity")
            )

            profile["participation_propensity_source"] = (
                calibrated.get(
                    "participation_propensity_source"
                )
            )

            profile["participation_group"] = (
                calibrated.get(
                    "participation_group",
                    profile.get("participation_group")
                )
            )

    # 3. Gom lịch sử bỏ phiếu theo từng Agent
    vote_history = {}

    for agent_id, group in votes.groupby("voter_norm"):

        history = []

        for _, vote in group.iterrows():

            history.append({
                "vote_id": vote["vote_id"],
                "proposal_id": vote["proposal_id"],
                "proposal_id_norm": vote["proposal_id_norm"],
                "voting_power": float(vote["voting_power"]),
                "choice": vote["choice"],
                "choice_index": vote["choice_index"],
                "created": vote["created"],
                "vp_state": vote["vp_state"]
            })

        vote_history[agent_id] = history

    # 4. Tổng hợp danh sách Agent
    all_agent_ids = (
        set(profile_lookup.keys())
        | set(vote_history.keys())
    )

    agent_records = []

    for agent_id in sorted(all_agent_ids):

        profile = profile_lookup.get(agent_id, {})
        history = vote_history.get(agent_id, [])

        observed_proposal_count = len(history)

        # Lấy địa chỉ ví gốc
        voter_address = profile.get("voter")

        if not voter_address and history:

            matching_vote = votes[
                votes["voter_norm"] == agent_id
            ]

            if not matching_vote.empty:
                voter_address = matching_vote.iloc[0]["voter"]

        # 5. Tạo hồ sơ Agent
        record = {

            "agent_id": agent_id,
            "voter": voter_address,

            "proposal_count": profile.get("proposal_count"),

            "avg_vp": profile.get("avg_vp"),
            "median_vp": profile.get("median_vp"),
            "avg_vp_share": profile.get("avg_vp_share"),
            "median_vp_share": profile.get("median_vp_share"),
            "max_vp_share": profile.get("max_vp_share"),

            "avg_rank_score": profile.get("avg_rank_score"),
            "median_rank_score": profile.get("median_rank_score"),

            # Dữ liệu Participation
            "observed_participation_rate": profile.get(
                "observed_participation_rate"
            ),

            "participation_propensity": profile.get(
                "participation_propensity", profile.get("observed_participation_rate")
            ),

            "participation_propensity_source": profile.get(
                "participation_propensity_source", "observed_frequency_proxy"
            ),

            "participation_group": profile.get(
                "participation_group"
            ),

            "observed_proposal_count": observed_proposal_count,

            # Lịch sử Voting Power theo Proposal
            "vote_history": history
        }

        agent_records.append(record)

    return pd.DataFrame(agent_records)


def get_agent_voting_power(agent_profile, proposal_id):
    """
    Tra cứu Voting Power của Agent
    trong một Proposal cụ thể.

    Trả về None nếu không có dữ liệu quan sát.
    """

    proposal_id = str(proposal_id).strip().lower()

    for vote in agent_profile["vote_history"]:

        if vote["proposal_id_norm"] == proposal_id:
            return vote["voting_power"]

    return None
