
from src.data_loader import load_uniswap_dataset
from src.data_processor import process_dataset
from src.agent_profiles import build_agent_profiles
from src.agents import create_agents
from src.environment import DAOEnvironment
from src.model import DAOModel


def main():
    print("\n===== VOTING POWER CONCENTRATION CHECK =====")

    # Chuẩn bị dữ liệu
    dataset = load_uniswap_dataset()
    processed = process_dataset(dataset)

    profiles = build_agent_profiles(processed)
    agents = create_agents(profiles)

    environment = DAOEnvironment(
        processed["proposals"]
    )

    # Chạy lại mô phỏng với cùng random seed
    model = DAOModel(
        agents=agents,
        environment=environment,
        random_seed=42
    )

    proposal_id = environment.get_proposal_ids()[0]
    result = model.run_proposal(proposal_id)

    # Sắp xếp Agent theo Voting Power giảm dần
    sorted_votes = sorted(
        [vote for vote in result["votes"] if vote["participated"]],
        key=lambda vote: vote["voting_power"],
        reverse=True
    )

    total_vp = result["total_participating_vp"]

    print("\n===== TOP 10 AGENTS =====")

    for index, vote in enumerate(sorted_votes[:10], start=1):
        share = (
            vote["voting_power"] / total_vp * 100
            if total_vp > 0
            else 0
        )

        print(f"\nRank: {index}")
        print("Wallet:", vote["voter"])
        print("Voting Power:", vote["voting_power"])
        print("Voting Power Share:", round(share, 6), "%")
        print("Choice:", vote["choice"])

    # Kiểm tra tổng Voting Power
    print("\n===== CONCENTRATION SUMMARY =====")

    for number in [1, 5, 10]:
        top_vp = sum(
            vote["voting_power"]
            for vote in sorted_votes[:number]
        )

        share = (
            top_vp / total_vp * 100
            if total_vp > 0
            else 0
        )

        print(f"Top {number} VP:", top_vp)
        print(f"Top {number} Share:", round(share, 6), "%")

    print("\n===== DATA CONSISTENCY =====")
    print("Participating Agents:", len(sorted_votes))
    print("Total Participating VP:", total_vp)

    calculated_total = sum(
        vote["voting_power"]
        for vote in sorted_votes
    )

    print("Calculated VP:", calculated_total)

    assert abs(calculated_total - total_vp) < 1e-6

    print("\nCONCENTRATION CHECK COMPLETED!")


if __name__ == "__main__":
    main()
