class DAOEnvironment:
    def __init__(self, proposals):
        self.proposals = proposals.copy()

        self.proposals_by_id = {}
        self.current_proposal = None
        self.current_proposal_id = None

        self._build_proposal_index()

    def _build_proposal_index(self):
        required_columns = [
            "proposal_id",
            "proposal_id_norm",
            "title",
            "choices_parsed"
        ]

        missing_columns = [
            column
            for column in required_columns
            if column not in self.proposals.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Thiếu cột Proposal: {missing_columns}"
            )

        for _, row in self.proposals.iterrows():
            proposal_id = row["proposal_id_norm"]

            if proposal_id in self.proposals_by_id:
                raise ValueError(
                    f"Proposal ID bị trùng: {proposal_id}"
                )

            self.proposals_by_id[proposal_id] = row.to_dict()

    def get_proposal_ids(self):
        return list(self.proposals_by_id.keys())

    def get_proposal(self, proposal_id):
        proposal_id = str(proposal_id).strip().lower()

        proposal = self.proposals_by_id.get(proposal_id)

        if proposal is None:
            raise ValueError(
                f"Không tìm thấy Proposal: {proposal_id}"
            )

        return proposal

    def get_proposal_choices(self, proposal_id):
        proposal = self.get_proposal(proposal_id)

        choices = proposal["choices_parsed"]

        if not isinstance(choices, list):
            raise ValueError(
                "Dữ liệu lựa chọn của Proposal không hợp lệ."
            )

        return choices

    def activate_proposal(self, proposal_id, agents):
        proposal = self.get_proposal(proposal_id)

        self.current_proposal = proposal
        self.current_proposal_id = proposal["proposal_id_norm"]

        for agent in agents:
            agent.reset()

            agent.current_proposal_id = self.current_proposal_id

            agent.current_voting_power = agent.get_voting_power(
                self.current_proposal_id
            )

        return self.current_proposal

    def get_current_proposal(self):
        return self.current_proposal