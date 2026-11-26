
import random
import math


class DAOModel:

    def __init__(self, agents, environment, random_seed=42):

        self.agents = agents
        self.environment = environment

        self.rng = random.Random(random_seed)
        self.random_seed = random_seed

        self.results = []

    def _get_choice_label(self, choice_code, choices):
        """
        Chuyển mã lựa chọn lịch sử thành tên lựa chọn.

        Snapshot sử dụng mã bắt đầu từ 1:
        1 -> For
        2 -> Against
        3 -> Abstain

        Choice chỉ được sử dụng để tham khảo dữ liệu lịch sử,
        không ảnh hưởng đến quyết định Participation.
        """

        try:
            choice_index = int(float(choice_code))

        except (ValueError, TypeError):
            return None

        if choice_index < 1 or choice_index > len(choices):
            return None

        return choices[choice_index - 1]

    def run_proposal(self, proposal_id):
        """
        Mô phỏng hành vi tham gia của các Agent
        trong một Proposal.

        Trọng tâm:
        - Participation
        - Voting Power
        - Mức độ tập trung quyền biểu quyết

        Không dự đoán lựa chọn For / Against / Abstain.
        """

        # =====================================
        # BƯỚC 1: KÍCH HOẠT PROPOSAL
        # =====================================

        proposal = self.environment.activate_proposal(
            proposal_id,
            self.agents
        )

        current_proposal_id = (
            self.environment.current_proposal_id
        )

        choices = self.environment.get_proposal_choices(
            current_proposal_id
        )

        # =====================================
        # BƯỚC 2: KHỞI TẠO BIẾN THỐNG KÊ
        # =====================================

        total_agents = len(self.agents)

        agents_with_observed_vp = 0
        agents_without_observed_vp = 0

        participated_count = 0

        total_observed_vp = 0.0
        total_participating_vp = 0.0
        total_nonparticipating_vp = 0.0

        vote_records = []

        # Choice chỉ phục vụ tham khảo lịch sử
        choice_results = {
            choice: {
                "vote_count": 0,
                "total_voting_power": 0.0
            }
            for choice in choices
        }

        # =====================================
        # BƯỚC 3: DUYỆT QUA TỪNG AGENT
        # =====================================

        for agent in self.agents:

            voting_power = agent.current_voting_power

            # ---------------------------------
            # 3.1. Kiểm tra dữ liệu Voting Power
            # ---------------------------------

            if voting_power is None:

                agents_without_observed_vp += 1
                continue

            voting_power = float(voting_power)

            if (
                not math.isfinite(voting_power)
                or voting_power <= 0
            ):

                raise ValueError(
                    f"Voting Power không hợp lệ: "
                    f"{agent.agent_id}"
                )

            agents_with_observed_vp += 1
            total_observed_vp += voting_power

            # ---------------------------------
            # 3.2. Agent quyết định tham gia
            # ---------------------------------

            # Sử dụng Participation Propensity
            # đã được truyền từ Calibration.

            will_participate = agent.decide_participation(
                self.rng
            )

            # ---------------------------------
            # 3.3. Agent không tham gia
            # ---------------------------------

            if not will_participate:

                total_nonparticipating_vp += voting_power

                vote_records.append({
                    "agent_id": agent.agent_id,
                    "voter": agent.voter,
                    "voting_power": voting_power,
                    "participated": False,
                    "choice": None
                })

                continue

            # ---------------------------------
            # 3.4. Agent tham gia
            # ---------------------------------

            agent.has_participated = True

            participated_count += 1
            total_participating_vp += voting_power

            # Choice lịch sử chỉ dùng để tham khảo.
            # Không có Choice vẫn không ảnh hưởng
            # đến kết quả Participation và Voting Power.

            historical_choice = agent.get_historical_choice(
                current_proposal_id
            )

            choice_label = self._get_choice_label(
                historical_choice,
                choices
            )

            agent.current_choice = choice_label

            if choice_label in choice_results:

                choice_results[choice_label]["vote_count"] += 1

                choice_results[choice_label][
                    "total_voting_power"
                ] += voting_power

            vote_records.append({

                "agent_id": agent.agent_id,
                "voter": agent.voter,

                "voting_power": voting_power,

                "participated": True,

                "choice_code": historical_choice,
                "choice": choice_label

            })

        # =====================================
        # BƯỚC 4: TÍNH PARTICIPATION RATE
        # =====================================

        if agents_with_observed_vp > 0:

            participation_rate = (
                participated_count
                / agents_with_observed_vp
            )

            agent_vp_observation_rate = (
                agents_with_observed_vp
                / total_agents
            )

        else:

            participation_rate = 0.0
            agent_vp_observation_rate = 0.0

        # Tỷ trọng Voting Power của nhóm tham gia
        if total_observed_vp > 0:

            participating_vp_share = (
                total_participating_vp
                / total_observed_vp
            )

        else:

            participating_vp_share = 0.0

        # =====================================
        # BƯỚC 5: TỔNG HỢP KẾT QUẢ
        # =====================================

        result = {

            "proposal_id": current_proposal_id,

            "title": proposal["title"],

            "random_seed": self.random_seed,

            # Quy mô Agent
            "total_agents": total_agents,

            "agents_with_observed_vp": (
                agents_with_observed_vp
            ),

            "agents_without_observed_vp": (
                agents_without_observed_vp
            ),

            "agent_vp_observation_rate": (
                agent_vp_observation_rate
            ),

            # Participation
            "participated_count": participated_count,

            "nonparticipated_count": (
                agents_with_observed_vp
                - participated_count
            ),

            "simulated_participation_rate": (
                participation_rate
            ),

            # Giữ lại để tương thích với metrics.py cũ.
            # Đây là tỷ lệ mô phỏng, không phải tỷ lệ quan sát.
            "observed_participation_rate": (
                participation_rate
            ),

            # Voting Power
            "total_observed_vp": total_observed_vp,

            "total_participating_vp": (
                total_participating_vp
            ),

            "total_nonparticipating_vp": (
                total_nonparticipating_vp
            ),

            "participating_vp_share": (
                participating_vp_share
            ),

            # Choice lịch sử, chỉ dùng tham khảo
            "choice_results": choice_results,

            # Chi tiết từng Agent
            "votes": vote_records

        }

        self.results.append(result)

        return result
