
from src.data_loader import load_uniswap_dataset
from src.data_processor import process_dataset
from src.agent_profiles import build_agent_profiles
from src.agents import create_agents
from src.environment import DAOEnvironment
from src.model import DAOModel

from src.metrics import calculate_all_metrics


def main():
    print("\n===== DAO METRICS TEST =====")

    # Bước 1: Chuẩn bị dữ liệu
    dataset = load_uniswap_dataset()
    processed = process_dataset(dataset)

    profiles = build_agent_profiles(processed)
    agents = create_agents(profiles)

    environment = DAOEnvironment(
        processed["proposals"]
    )

    # Bước 2: Chạy mô hình
    model = DAOModel(
        agents=agents,
        environment=environment,
        random_seed=42
    )

    proposal_id = environment.get_proposal_ids()[0]
    result = model.run_proposal(proposal_id)

    # Bước 3: Tính toán Metrics
    metrics = calculate_all_metrics(result)

    participation = metrics["participation"]
    voting_power = metrics["voting_power"]
    choices = metrics["choices"]

    # Bước 4: Hiển thị Participation Metrics
    print("\n===== PARTICIPATION METRICS =====")

    for key, value in participation.items():
        print(f"{key}: {value}")

    # Bước 5: Hiển thị Voting Power Metrics
    print("\n===== VOTING POWER METRICS =====")

    for key, value in voting_power.items():
        print(f"{key}: {value}")

    # Bước 6: Hiển thị Choice Metrics
    print("\n===== CHOICE METRICS =====")

    for choice, data in choices.items():
        print(f"\nChoice: {choice}")

        for key, value in data.items():
            print(f"{key}: {value}")

    # Bước 7: Kiểm tra tính hợp lệ
    assert (
        voting_power["participant_count"]
        == result["participated_count"]
    )

    assert 0 <= voting_power["hhi"] <= 1

    assert 0 <= voting_power["gini"] <= 1

    assert voting_power["effective_voters"] >= 1

    assert (
        voting_power["top1_share"]
        <= voting_power["top5_share"]
        <= voting_power["top10_share"]
        <= 1
    )

    assert abs(
        sum(
            data["voting_power_share"]
            for data in choices.values()
        ) - 1
    ) < 1e-8

    assert abs(
        sum(
            data["vote_share"]
            for data in choices.values()
        ) - 1
    ) < 1e-8

    print("\nALL METRICS TESTS PASSED!")


if __name__ == "__main__":
    main()
