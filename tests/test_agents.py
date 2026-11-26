import random

from src.data_loader import load_uniswap_dataset
from src.data_processor import process_dataset
from src.agent_profiles import build_agent_profiles
from src.agents import create_agents


def main():
    print("\n===== AGENT CLASS TEST =====")

    dataset = load_uniswap_dataset()
    processed = process_dataset(dataset)
    profiles = build_agent_profiles(processed)

    agents = create_agents(profiles)

    print("\nTotal Agents:", len(agents))
    assert len(agents) == 836

    agent = agents[0]

    print("\n===== SAMPLE AGENT =====")
    print("Agent ID:", agent.agent_id)
    print("Wallet:", agent.voter)
    print("Participation group:", agent.participation_group)
    print("Participation propensity:", agent.participation_propensity)
    print("Average Voting Power:", agent.avg_vp)
    print("Vote history:", len(agent.vote_history))

    rng = random.Random(42)
    decision = agent.decide_participation(rng)

    print("\nParticipation decision:", decision)
    assert isinstance(decision, bool)

    if agent.vote_history:
        sample_vote = agent.vote_history[0]

        proposal_id = sample_vote["proposal_id"]
        expected_vp = sample_vote["voting_power"]

        actual_vp = agent.get_voting_power(proposal_id)

        print("\n===== VOTING POWER TEST =====")
        print("Expected:", expected_vp)
        print("Actual:", actual_vp)

        assert actual_vp == expected_vp

        historical_choice = agent.get_historical_choice(proposal_id)

        print("Historical choice:", historical_choice)

        assert historical_choice == sample_vote["choice"]

    agent.has_participated = True
    agent.current_proposal_id = "test_proposal"
    agent.current_voting_power = 100
    agent.current_choice = "For"

    agent.reset()

    assert agent.has_participated is False
    assert agent.current_proposal_id is None
    assert agent.current_voting_power is None
    assert agent.current_choice is None

    assert len(agent.vote_history) > 0

    agent.participation_propensity = 1.0
    assert agent.decide_participation(random.Random(42)) is True

    agent.participation_propensity = 0.0
    assert agent.decide_participation(random.Random(42)) is False

    print("\nALL AGENT TESTS PASSED!")


if __name__ == "__main__":
    main()