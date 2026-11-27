# DAO Voting ABM — Uniswap Governance

A local Streamlit research dashboard for exploring governance-vote participation and Voting Power concentration using observed Uniswap Governance records and transparent synthetic assumptions.

## Research scope

The model simulates **whether agents participate** using a stochastic draw from a Participation Propensity proxy. It does **not** predict For/Against/Abstain or proposal passage. Historical choices are references only. Wallets observed in the downloaded dataset are not a complete electorate.

## Contents

- `data/real/uniswap_governance/`: dataset used by the app. **Empty at first; downloaded automatically from Uniswap (Snapshot) on first launch**
- `data/bundled_sample/`: a static sample copy of the dataset (offline fallback / used by tests)
- `src/`: loader, validator, processor, calibration, profiles, agent/environment/model, metrics, synthetic scenarios, runner
- `pages/`: four Streamlit dashboard pages
- `tests/`: pytest checks
- `docs/`: architecture, methodology, data dictionary, progress

## Windows quick start

1. Install Python 3.11+ from python.org (check _Add Python to PATH_).
2. Open PowerShell in this folder.
3. Create and activate environment:
   ```powershell
   py -3.13 -m venv .venv
   .venv\Scripts\activate.bat
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
4. (Optional) Test: `python -m pytest -q`
5. Launch (the first launch downloads Uniswap Governance data from Snapshot — needs Internet, ~20–30 seconds):
   ```powershell
   streamlit run app.py
   ```
6. Open the local URL printed by Streamlit. Choose pages from the left navigation.

## Pages

1. **Real Data Management** — dataset overview, quality checks, profiles, calibration, CSV exports.
2. **Real Data Simulation** — proposal-specific observed Voting Power, seeded participation, metrics, vote-level export.
3. **Synthetic Simulation** — configurable synthetic population and scenario, repeated Monte Carlo runs, statistics and CSV exports.
4. **Comparison & Evaluation** — compare session results. This comparison is exploratory and is not model validation.

## Model and metrics

Participation: `participate_i ~ Bernoulli(propensity_i)`. Propensity is calibrated to the observed participation frequency over proposals in this dataset; it is not a conditional electorate probability. Voting Power is looked up proposal-by-proposal from observed records. Concentration metrics are computed among participants: HHI, Gini, Effective Voters (`1/HHI`), largest holder and cumulative top-percentile shares. Top 1/5/10% use ceiling of percentage times participant count.

## Dataset: download from Uniswap (Snapshot)

- On first launch the app calls the public Snapshot Hub GraphQL API (`https://hub.snapshot.org/graphql`), space `uniswapgovernance.eth`, takes the **N most recent closed proposals (default 20)** and all their votes, then writes `proposals.csv`, `votes.csv`, `agent_profiles.csv`, `proposals_enriched.csv` and `inspection_summary.json` into `data/real/uniswap_governance/`. Later launches reuse those files without any network access.
- To fetch fresh data (or a different number of proposals): page **Real Data Management → "Tải lại dữ liệu từ Uniswap"**. Old files are replaced only if the whole download succeeds.
- Votes with zero/invalid Voting Power are skipped (counted in `inspection_summary.json → source`). If you are rate-limited, set the environment variable `SNAPSHOT_API_KEY`.
- No Internet? The error screen offers a button to load the bundled sample from `data/bundled_sample/` instead.
- Counts shown in the app are computed from whatever data is currently loaded; they change when you refresh. Missing VP for a wallet/proposal means **unobserved**, not zero VP.

## Exports

Dashboard pages provide CSV downloads for profiles, calibrated profiles, simulated vote rows, synthetic population, Monte Carlo metrics and comparison. Simulation exports are also automatically timestamp-saved under `data/results/` (JSON and CSV where applicable).

## Limitations

- The observed dataset does not contain all DAO members/electorate or their eligibility at each proposal.
- Participation frequency proxy uses proposal counts in this sample and can be biased by time/eligibility/selection.
- Synthetic distributions/scenarios are assumptions for sensitivity experiments; no calibration claim is made.
- Historical choices are not predicted; scalar choice codes may be displayed as references. The 159 structured JSON choice-map records in the dataset are preserved but are not collapsed to a single label. Similarity in choices is not evidence of collusion.
- Streamlit runtime availability depends on installing project dependencies.
