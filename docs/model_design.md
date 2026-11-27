# Model Design

## Agents
One observed wallet is represented by an Agent. Profile properties include historical participation proxy, grouping and vote history. Participation and voting power are independent: a propensity draw determines participation; proposal-specific observed VP is assigned by the Environment.


## Participation
For Agent i: `P_i = observed_proposal_count_i / number_of_proposals_in_dataset`. This is a **frequency proxy** on the observed proposal sample, not an electorate-adjusted probability. At each simulated proposal, `participate_i = random() < P_i`. Random Seed controls reproducibility.


## Voting Power
VP is taken only from the selected Proposal's vote history. Missing VP is treated as unobserved and is excluded from the simulated electorate denominator. It is never imputed as zero or borrowed from another Proposal.


## Metrics
Participant HHI is sum of squared normalized VP shares. Gini is standard inequality measure on participant VP. Effective Voters = `1/HHI`. Top 1/5/10% share means cumulative share held by ceil(percent * participant count) largest participant VP wallets. Metrics describe the participant subset, not whole-DAO electorate.


## Synthetic scenarios
Synthetic populations are hypothetical. Distribution families: uniform, lognormal-skewed, and Pareto-like. Scenarios perturb VP concentration, group propensity inequality, population size, or combine effects. Synthetic outcomes are sensitivity analysis—not observations or predictive forecasts.
