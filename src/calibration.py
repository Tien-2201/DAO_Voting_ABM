
import pandas as pd


def calibrate_participation(
    processed_dataset,
    rare_max=0.25,
    active_min=0.75
):
    """
    Hiệu chỉnh dữ liệu Participation của các Agent.

    Phương pháp hiện tại:
    - Tính tần suất tham gia từ dữ liệu bỏ phiếu thực tế.
    - Sử dụng tần suất này làm Baseline Propensity Proxy.
    - Phân nhóm Agent theo ngưỡng Participation Rate.

    Lưu ý:
    Đây là tần suất tham gia trên tập Proposal quan sát,
    chưa phải xác suất tham gia có điều kiện đủ tư cách.
    """

    votes = processed_dataset["votes"].copy()
    proposals = processed_dataset["proposals"].copy()
    agents = processed_dataset["agents"].copy()

    # 1. Kiểm tra cấu trúc dữ liệu
    required_vote_columns = {
        "voter_norm",
        "proposal_id_norm"
    }

    required_proposal_columns = {
        "proposal_id_norm"
    }

    required_agent_columns = {
        "voter_norm",
        "proposal_count"
    }

    if not required_vote_columns.issubset(votes.columns):
        raise ValueError("Votes thiếu các cột cần thiết.")

    if not required_proposal_columns.issubset(proposals.columns):
        raise ValueError("Proposals thiếu proposal_id_norm.")

    if not required_agent_columns.issubset(agents.columns):
        raise ValueError("Agent profiles thiếu các cột cần thiết.")

    # 2. Xác định số Proposal quan sát
    total_proposals = proposals["proposal_id_norm"].nunique()

    if total_proposals <= 0:
        raise ValueError("Không có Proposal hợp lệ.")

    # 3. Đếm số Proposal mỗi Agent đã tham gia
    participation_counts = (
        votes.groupby("voter_norm")["proposal_id_norm"]
        .nunique()
    )

    result = agents.copy()

    result["observed_proposal_count"] = (
        result["voter_norm"]
        .map(participation_counts)
        .fillna(0)
        .astype(int)
    )

    result["total_observed_proposals"] = total_proposals

    # 4. Tính lại Participation Frequency
    result["observed_participation_rate"] = (
        result["observed_proposal_count"]
        / total_proposals
    )

    # 5. Đối chiếu số Proposal với dữ liệu profile gốc
    result["proposal_count_matches_votes"] = (
        pd.to_numeric(
            result["proposal_count"],
            errors="coerce"
        )
        == result["observed_proposal_count"]
    )

    # 6. Baseline Propensity Proxy
    result["participation_propensity"] = (
        result["observed_participation_rate"]
    )

    result["participation_propensity_source"] = (
        "observed_frequency_proxy"
    )

    result["calibration_method"] = (
        "empirical_participation_frequency"
    )

    # 7. Phân nhóm Agent
    def classify_participation(rate):

        if rate <= rare_max:
            return "Rare"

        if rate < active_min:
            return "Occasional"

        return "Active"

    result["participation_group"] = (
        result["observed_participation_rate"]
        .apply(classify_participation)
    )

    return result


def summarize_calibration(calibrated_agents):
    """
    Tổng hợp kết quả hiệu chỉnh Participation.
    """

    summary = {
        "total_agents": len(calibrated_agents),

        "mean_participation_rate": (
            calibrated_agents[
                "observed_participation_rate"
            ].mean()
        ),

        "mean_propensity_proxy": (
            calibrated_agents[
                "participation_propensity"
            ].mean()
        ),

        "proposal_count_mismatches": (
            ~calibrated_agents[
                "proposal_count_matches_votes"
            ]
        ).sum(),

        "participation_groups": (
            calibrated_agents[
                "participation_group"
            ].value_counts().to_dict()
        )
    }

    return summary
