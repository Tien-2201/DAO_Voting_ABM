# Data Dictionary (core)

- `votes.csv`: raw vote record; `proposal_id`, `voter`, `voting_power`, `choice`, `created`, `vp_state`.
- `proposals.csv`: proposal metadata; title, choices, start/end, state, votes_count, scores.
- `agent_profiles.csv`: observed wallet summary features such as proposal_count, avg/median VP, VP shares/rank summaries, observed participation rate and participation group.
- Processed tables append `_norm` identifiers; timestamps become UTC datetimes; choices/scores are parsed JSON; VP is numeric.
- `vote_history` in generated profiles is a list of proposal-specific observations; VP is not wallet-global.

Some Snapshot vote `choice` fields are scalar codes, while 159 rows are structured JSON choice maps. Maps are preserved; the model does not force them into a single choice label.
