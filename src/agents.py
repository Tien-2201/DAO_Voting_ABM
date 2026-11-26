
import random
import math


class Agent:
    def __init__(self, profile):
        self.agent_id = profile["agent_id"]
        self.voter = profile["voter"]

        # Nhóm hành vi tham gia
        self.participation_group = profile.get(
            "participation_group"
        )

        # Tần suất tham gia quan sát
        self.observed_participation_rate = (
            self._validate_probability(
                profile.get("observed_participation_rate"),
                "Observed participation rate"
            )
        )

        # Xác suất sử dụng trong mô phỏng
        self.participation_propensity = (
            self._validate_probability(
                profile.get("participation_propensity"),
                "Participation propensity"
            )
        )

        # Nguồn xác định xác suất
        self.participation_source = profile.get(
            "participation_propensity_source"
        )

        # Thông tin Voting Power
        self.avg_vp = profile.get("avg_vp")
        self.median_vp = profile.get("median_vp")
        self.avg_vp_share = profile.get("avg_vp_share")
        self.max_vp_share = profile.get("max_vp_share")

        # Lịch sử biểu quyết
        self.vote_history = profile.get(
            "vote_history", []
        )

        # Trạng thái phiên mô phỏng
        self.has_participated = False
        self.current_proposal_id = None
        self.current_voting_power = None
        self.current_choice = None

    @staticmethod
    def _validate_probability(value, name):
        if value is None:
            return None

        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{name} không hợp lệ.")

        if (
            not math.isfinite(value)
            or not 0.0 <= value <= 1.0
        ):
            raise ValueError(
                f"{name} phải nằm trong [0, 1]."
            )

        return value

    def set_participation_propensity(
        self,
        probability,
        source
    ):
        """
        Thiết lập xác suất tham gia.

        Nguồn:
        - observed_frequency_proxy
        - group_estimate
        - assumed
        """

        valid_sources = {
            "observed_frequency_proxy",
            "group_estimate",
            "assumed"
        }

        if source not in valid_sources:
            raise ValueError(
                f"Nguồn xác suất không hợp lệ: {source}"
            )

        probability = self._validate_probability(
            probability,
            "Participation propensity"
        )

        if probability is None:
            raise ValueError(
                "Participation propensity không được để trống."
            )

        self.participation_propensity = probability
        self.participation_source = source

    def decide_participation(self, rng=None):
        if self.participation_propensity is None:
            raise ValueError(
                f"Agent {self.agent_id} chưa có "
                "Participation Propensity."
            )

        if rng is None:
            rng = random

        return (
            rng.random() < self.participation_propensity
        )

    def get_voting_power(self, proposal_id):
        proposal_id = str(proposal_id).strip().lower()

        for vote in self.vote_history:
            if vote["proposal_id_norm"] == proposal_id:
                return float(vote["voting_power"])

        return None

    def get_historical_choice(self, proposal_id):
        proposal_id = str(proposal_id).strip().lower()

        for vote in self.vote_history:
            if vote["proposal_id_norm"] == proposal_id:
                return vote["choice"]

        return None

    def reset(self):
        self.has_participated = False
        self.current_proposal_id = None
        self.current_voting_power = None
        self.current_choice = None


def create_agents(agent_profiles):
    agents = []

    for _, profile in agent_profiles.iterrows():
        agents.append(Agent(profile.to_dict()))

    return agents
