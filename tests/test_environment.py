from src.data_loader import load_uniswap_dataset
from src.data_processor import process_dataset
from src.agent_profiles import build_agent_profiles
from src.agents import create_agents
from src.environment import DAOEnvironment


def main():
    print("\n===== DAO ENVIRONMENT TEST =====")

    # 1. Load và xử lý dữ liệu
    dataset = load_uniswap_dataset()
    processed = process_dataset(dataset)

    # 2. Tạo Agent
    profiles = build_agent_profiles(processed)
    agents = create_agents(profiles)

    # 3. Khởi tạo môi trường DAO
    environment = DAOEnvironment(processed["proposals"])

    proposal_ids = environment.get_proposal_ids()

    print("\nTotal Proposals:", len(proposal_ids))
    print("Total Agents:", len(agents))

    assert len(proposal_ids) == 20
    assert len(agents) == 836

    # 4. Lấy thông tin Proposal đầu tiên
    proposal_id = proposal_ids[0]

    proposal = environment.get_proposal(proposal_id)

    print("\n===== SAMPLE PROPOSAL =====")
    print("Proposal ID:", proposal["proposal_id"])
    print("Title:", proposal["title"])

    choices = environment.get_proposal_choices(proposal_id)

    print("Choices:", choices)

    assert isinstance(choices, list)
    assert len(choices) > 0

    # 5. Kích hoạt Proposal
    environment.activate_proposal(proposal_id, agents)

    current_proposal = environment.get_current_proposal()

    print("\n===== ACTIVE PROPOSAL =====")
    print("Current Proposal ID:", environment.current_proposal_id)
    print("Current Proposal Title:", current_proposal["title"])

    assert environment.current_proposal_id == proposal_id

    # 6. Kiểm tra trạng thái Agent
    print("\n===== AGENT ENVIRONMENT CHECK =====")

    agent = agents[0]

    print("Agent ID:", agent.agent_id)
    print("Current Proposal:", agent.current_proposal_id)
    print("Current Voting Power:", agent.current_voting_power)
    print("Has participated:", agent.has_participated)

    assert agent.current_proposal_id == proposal_id
    assert agent.has_participated is False

    expected_vp = agent.get_voting_power(proposal_id)

    assert agent.current_voting_power == expected_vp

    # 7. Kiểm tra toàn bộ Agent
    for agent in agents:
        assert agent.current_proposal_id == proposal_id
        assert agent.has_participated is False
        assert agent.current_voting_power == agent.get_voting_power(
            proposal_id
        )

    print("\nAll Agents initialized correctly!")

    # 8. Kiểm tra Proposal không tồn tại
    try:
        environment.get_proposal("invalid_proposal_id")
        raise AssertionError("Expected ValueError was not raised.")
    except ValueError:
        print("Invalid Proposal test: PASSED")

    print("\nALL ENVIRONMENT TESTS PASSED!")


if __name__ == "__main__":
    main()