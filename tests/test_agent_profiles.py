
from src.data_loader import load_uniswap_dataset
from src.data_processor import process_dataset

from src.agent_profiles import (
    build_agent_profiles,
    get_agent_voting_power
)


def main():

    print("\n===== AGENT PROFILES TEST =====")

    # Bước 1: Đọc dữ liệu gốc
    dataset = load_uniswap_dataset()

    # Bước 2: Chuẩn hóa dữ liệu
    processed = process_dataset(dataset)

    # Bước 3: Xây dựng hồ sơ Agent
    agents = build_agent_profiles(processed)

    print("\nTotal Agents:", len(agents))

    print(
        "Unique Agent IDs:",
        agents["agent_id"].nunique()
    )

    print(
        "Agents with vote history:",
        (agents["observed_proposal_count"] > 0).sum()
    )

    # Bước 4: Kiểm tra một Agent
    agent = agents.iloc[0]

    print("\n===== SAMPLE AGENT =====")

    print("Agent ID:", agent["agent_id"])

    print("Wallet:", agent["voter"])

    print(
        "Participation group:",
        agent["participation_group"]
    )

    print(
        "Profile proposal count:",
        agent["proposal_count"]
    )

    print(
        "Observed proposal count:",
        agent["observed_proposal_count"]
    )

    print("\nVote history:")

    for vote in agent["vote_history"][:5]:

        print(
            "Proposal:",
            vote["proposal_id"][:12],
            "| Voting Power:",
            vote["voting_power"],
            "| Choice:",
            vote["choice"]
        )

    # Bước 5: Kiểm tra tra cứu Voting Power
    if agent["vote_history"]:

        sample_vote = agent["vote_history"][0]

        voting_power = get_agent_voting_power(
            agent,
            sample_vote["proposal_id"]
        )

        print("\n===== VOTING POWER LOOKUP =====")

        print("Proposal:", sample_vote["proposal_id"])

        print("Expected:", sample_vote["voting_power"])

        print("Retrieved:", voting_power)

        assert voting_power == sample_vote["voting_power"]

    # Bước 6: Kiểm tra tính duy nhất
    assert agents["agent_id"].is_unique

    # Bước 7: Kiểm tra Voting Power trong toàn bộ lịch sử
    for _, row in agents.iterrows():

        for vote in row["vote_history"]:

            assert vote["voting_power"] > 0

    print("\nALL AGENT PROFILE TESTS PASSED!")


if __name__ == "__main__":
    main()
