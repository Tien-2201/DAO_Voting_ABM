
from src.data_loader import load_uniswap_dataset
from src.data_processor import process_dataset
from src.calibration import calibrate_participation
from src.agent_profiles import build_agent_profiles
from src.agents import create_agents
from src.environment import DAOEnvironment
from src.model import DAOModel
import math


def main():
    print("\n===== DAO MODEL TEST =====")

    # Bước 1: Chuẩn bị dữ liệu
    dataset = load_uniswap_dataset()
    processed = process_dataset(dataset)

    # Hiệu chỉnh Participation Propensity
    calibrated = calibrate_participation(processed)

    # Xây dựng hồ sơ Agent có Calibration
    profiles = build_agent_profiles(
        processed,
        calibrated
    )

    agents = create_agents(profiles)

    print("Total calibrated profiles:", len(profiles))
    print("Total initialized agents:", len(agents))

    environment = DAOEnvironment(
        processed["proposals"]
    )

    # Bước 2: Khởi tạo mô hình
    model = DAOModel(
        agents=agents,
        environment=environment,
        random_seed=42
    )

    # Bước 3: Chọn Proposal đầu tiên
    proposal_id = environment.get_proposal_ids()[0]

    # Bước 4: Chạy mô phỏng
    result = model.run_proposal(proposal_id)

    # Bước 5: Hiển thị kết quả
    print("\n===== PROPOSAL INFORMATION =====")
    print("Proposal:", result["title"])
    print("Proposal ID:", result["proposal_id"])

    print("\n===== PARTICIPATION RESULTS =====")
    print("Total Agents:", result["total_agents"])

    print(
        "Agents with observed VP:",
        result["agents_with_observed_vp"]
    )

    print(
        "Agents without observed VP:",
        result["agents_without_observed_vp"]
    )

    print(
        "Participated:",
        result["participated_count"]
    )

    print(
        "Did not participate:",
        result["nonparticipated_count"]
    )

    print(
        "Simulated Participation Rate:",
        round(
            result["simulated_participation_rate"] * 100,
            2
        ),
        "%"
    )

    print("\n===== VOTING POWER RESULTS =====")

    print(
        "Total Observed VP:",
        result["total_observed_vp"]
    )

    print(
        "Total Participating VP:",
        result["total_participating_vp"]
    )

    print(
        "Total Nonparticipating VP:",
        result["total_nonparticipating_vp"]
    )

    print(
        "Participating VP Share:",
        round(
            result["participating_vp_share"] * 100,
            2
        ),
        "%"
    )

    print("\n===== HISTORICAL CHOICE REFERENCE =====")

    for choice, data in result["choice_results"].items():

        print(f"\nChoice: {choice}")
        print("Vote Count:", data["vote_count"])

        print(
            "Total Voting Power:",
            data["total_voting_power"]
        )

    print("\n===== SAMPLE AGENT RECORDS =====")

    for vote in result["votes"][:5]:
        print(vote)

    # Bước 6: Kiểm tra tính hợp lệ

    assert result["total_agents"] == 836

    assert (
        result["agents_with_observed_vp"]
        + result["agents_without_observed_vp"]
        == result["total_agents"]
    )

    assert (
        result["participated_count"]
        <= result["agents_with_observed_vp"]
    )

    assert (
        result["participated_count"]
        + result["nonparticipated_count"]
        == result["agents_with_observed_vp"]
    )

    assert (
        0 <= result["simulated_participation_rate"] <= 1
    )

    assert (
        len(result["votes"])
        == result["agents_with_observed_vp"]
    )

    assert math.isclose(
        result["total_participating_vp"]
        + result["total_nonparticipating_vp"],
        result["total_observed_vp"],
        rel_tol=1e-9,
        abs_tol=1e-6
    )

    assert (
        0 <= result["participating_vp_share"] <= 1
    )

    assert math.isclose(
        sum(
            data["total_voting_power"]
            for data in result["choice_results"].values()
        ),
        result["total_participating_vp"],
        rel_tol=1e-9,
        abs_tol=1e-6
    )

    print("\nALL MODEL TESTS PASSED!")


if __name__ == "__main__":
    main()
