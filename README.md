# PesaPap Capstone: What drives active usage and churn?
Track B (Fintech and Mobile Money), Assignment 6A.

## Data source
Synthetic data produced by `src/generate_data.py` (seed 2026, no real individuals). Generator is included, so no external licence applies. Date accessed: N/A (generated on run).

## Reproduce everything
    python -m pip install --user -r requirements.txt
    $env:PESAPAP_SALT = "choose-a-secret"   # keep out of the repo
    python run_all.py     # generate -> clean -> log -> SQLite
    python run_sql.py     # run the 5 SQL analyses

## Tables (grain)
- users: one row per user. transactions: one row per transaction. channel_costs: channel x month.

## TODO (Day 3-4)
EDA notebook, KPI scorecard, statistical test, dashboard, Excel export, executive summary, ethics statement (docs/ethics.md).
