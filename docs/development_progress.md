# Development & Test Notes

## Starting audit
- Archive contained 836 wallet-profile rows, 4,279 vote rows and 20 proposals per its bundled summary.
- `app.py`, all four Streamlit pages, synthetic scenario and runner modules, several tests, and documentation were empty (0-byte files).
- Initial `pytest` baseline: no collected tests (exit code 5).
- Streamlit was not installed in the working runtime; pages were statically compiled but cannot be launched here.

## Implemented
- Offline local CSV/JSON loading, with required files checked and supplemental tables optional.
- Data quality report with missing columns as errors, missing/duplicate records and invalid timestamps as warnings, and sample counts as informational.
- Existing normalization, processor and calibration reused; calibrated propensity fallback is explicitly observed-frequency proxy.
- Existing ABM retained, seeded real Proposal simulation smoke-tested.
- Metrics repaired: participant-only filtering, explicit empty/one-participant handling, normalized Gini and cumulative Top 1/5/10-percent shares (percent of participants, using ceil), plus largest holder share.
- Synthetic population generator with uniform/lognormal-skewed/Pareto-like VP, participation groups, configurable concentration and propensity; scenarios Baseline, Voting Power Concentration, Participation Inequality, Community Growth, Combined Shock; Monte Carlo summary statistics.
- Four Streamlit pages implemented with data tables, metrics, controls, charts and CSV/JSON exports.
- README and docs rewritten to describe implementation and limitations.

## Test status
Run `python -m pytest -q` in the project root after packaging. Additional legacy tests are scripts; execute using `python tests/test_*.py` from project root or `PYTHONPATH=.`. Streamlit launch remains unverified in this container because Streamlit is unavailable.
