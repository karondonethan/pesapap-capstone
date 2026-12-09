# Project brief: What drives active usage and churn at PesaPap?

**Track:** B, Fintech and Mobile Money (Assignment 6A)
**Stakeholder:** Head of Growth, PesaPap (a mobile-money wallet in Kenya)

## Business question
Which acquisition channels and early behaviours produce users who stay active, and where should the next acquisition budget go?

## Decision it informs
Reallocate acquisition spend across channels next quarter, and decide whether to build an onboarding nudge for new users.

## Analytical questions
1. Which acquisition channel gives the highest 30-day retention?
2. How do monthly active users and transaction value trend over time?
3. Which transaction types and user segments drive most value?
4. Where in the user lifecycle is churn concentrated?
5. Does first-week activity predict later retention?

## Success criteria
- The recommendation names a specific channel to scale or cut, with a quantified difference.
- Retention differences are tested statistically (test statistic, p-value, effect size, confidence interval).
- Another analyst can clone the repository and reproduce every number and chart with `python run_all.py` then `python analyze.py`.

## Data
Synthetic data from `src/generate_data.py` (seed 2026): `users`, `transactions` and `channel_costs`, with about 8,000 users and 70,000 transactions over Jan 2025 to Jun 2026. The generator is included in the repository, so no external licence applies.
