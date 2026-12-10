# PesaPap Capstone: What drives active usage and churn?

Track B (Fintech and Mobile Money), Assignment 6A. Analyst: Nathan Karondo.

**Live dashboard:** https://datastudio.google.com/reporting/46951b6c-2586-4574-9eaf-53ea3c5d8f75

![Dashboard](outputs/dashboard_screenshot.png)

## Business question
Which acquisition channels and early behaviours produce users who stay active, and where should the next acquisition budget go? Stakeholder: Head of Growth. Full brief: [docs/brief.md](docs/brief.md).

## Headline results
- 30-day retention: Referral 79.8%, Agent Network 74.4%, Organic 69.2%, SMS Campaign 62.9%, Paid Social 57.9%.
- Referral vs Paid Social gap: 21.9 percentage points (95% CI 18.3 to 25.5), two-proportion z-test z = 11.44, p < 0.001, Cohen's h = 0.48.
- Users active in week 1 retain at 77.7% versus 50.8% for the rest.
- Cost per retained user: Referral KES 102 vs Paid
python -m pip install -r requirements.txt
$env:PESAPAP_SALT = "choose-a-secret" # PowerShell; use set PESAPAP_SALT=choose-a-secret in cmd
python run_all.py # generate -> clean (with log) -> SQLite
python run_sql.py # five SQL analyses
python analyze.py # EDA, KPIs, stats test, charts, Excel, docs
python export_dashboard.py # CSVs used by the Looker Studio dashboard

## Repository map
- `src/` generator, reusable cleaning functions (return a cleaning log), SQLite loader
- `sql/` five queries: JOIN, GROUP BY + HAVING, window functions (LAG, NTILE)
- `analyze.py` structured EDA, KPI scorecard, cohort retention, statistical tests, Excel export
- `outputs/` charts, KPI scorecard, stat tests, cohort table, `summary_table.xlsx`, cleaning log
- `docs/` brief, data-quality audit, ethics and privacy statement, executive summary

## Privacy
Phone numbers are salted SHA-256 hashes (salt supplied via environment variable, never stored in the repo), ages are banded, and all published outputs are aggregates. See [docs/ethics.md](docs/ethics.md).

## Limitations
Synthetic data with a built-in channel effect: the result shows the method works, not that real users behave this way. Findings are associations and should be confirmed with a randomised budget test.
