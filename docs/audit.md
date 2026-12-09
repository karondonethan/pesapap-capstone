# Data quality audit (six dimensions)

| Dimension | Table | Rule | Rows affected | Justification |
|---|---|---|---|---|
| Uniqueness | users | `duplicate_users_removed` | 40 | Same user_id repeated; keep first record (uniqueness) |
| Consistency | users | `channel_standardised` | 960 | Spelling/case variants mapped to 5 canonical channels (consistency) |
| Other | users | `channel_unmapped_dropped` | 0 | Channel not in the canonical list cannot be attributed |
| Completeness | users | `county_missing_to_Unknown` | 320 | Keep the user; label Unknown rather than impute a guess (completeness) |
| Validity | users | `age_invalid_to_null` | 25 | Age outside 18-70 is impossible for registered adults (validity) |
| Validity | users | `phone_invalid_flagged` | 60 | Truncated numbers cannot be normalised; hash is NULL (validity) |
| Privacy | users | `phone_pseudonymised_and_dropped` | 8,000 | Salted SHA-256 (first 16 hex); raw number and exact age removed (privacy, Section 3.23) |
| Timeliness | users | `bad_signup_date_dropped` | 0 | Unparseable or future signup date (timeliness) |
| Uniqueness | transactions | `duplicate_txns_removed` | 705 | Same txn_id repeated (uniqueness) |
| Consistency | transactions | `txn_type_standardised` | 2,117 | Case/format variants mapped to canonical codes (consistency) |
| Other | transactions | `txn_type_unmapped_dropped` | 0 | Unknown transaction type |
| Timeliness | transactions | `future_dated_dropped` | 150 | Date after data cutoff is impossible (timeliness) |
| Validity | transactions | `non_positive_amount_dropped` | 350 | Dropped, not sign-flipped: sign cannot be verified, share is <1%, and genuine refunds are already status='reversed' |
| Accuracy | transactions | `amount_over_limit_dropped` | 121 | Above the KES 250,000 per-txn ceiling: decimal-shift errors (accuracy) |
| Accuracy | transactions | `amount_outlier_dropped` | 21 | log-amount z-score > 4 within txn_type: decimal-shift errors that pass the ceiling (accuracy) |
| Validity | transactions | `fee_invalid_dropped` | 0 | Fee negative or larger than the amount (accuracy) |
| Validity (referential) | transactions | `orphan_user_dropped` | 29 | user_id not in users: breaks referential integrity |
| Timeliness | transactions | `txn_before_signup_dropped` | 193 | Transaction precedes the user's signup (timeliness/logic) |

Source: `outputs/cleaning_log.csv`, produced by `src/clean.py`.
