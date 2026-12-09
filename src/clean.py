"""
Reusable cleaning pipeline. Each function returns (clean_df, log_df).
The log records: rule, rows_affected, justification.
Personal data (phone_number) is pseudonymised with a salted SHA-256 and then dropped.
"""
import hashlib, os, re
import numpy as np
import pandas as pd

CUTOFF = pd.Timestamp("2026-06-30")
LAUNCH = pd.Timestamp("2025-01-01")
MAX_TXN_KES = 250_000      # per-transaction ceiling used by Kenyan mobile-money limits

CHANNEL_MAP = {"referral": "Referral", "referal": "Referral", "paid social": "Paid Social",
               "paid_social": "Paid Social", "paid-social": "Paid Social", "sms campaign": "SMS Campaign",
               "sms": "SMS Campaign", "agent network": "Agent Network", "agent": "Agent Network", "organic": "Organic"}
TYPE_MAP = {"p2p transfer": "p2p_transfer", "p2p_transfer": "p2p_transfer", "cash_out": "cash_out",
            "cash out": "cash_out", "merchant pay": "merchant_pay", "merchant_pay": "merchant_pay",
            "bill_payment": "bill_payment", "airtime": "airtime", "savings_deposit": "savings_deposit"}


def _log(log, rule, n, why):
    log.append((rule, int(n), why))


def _salt():
    s = os.environ.get("PESAPAP_SALT")
    if not s:
        print("WARNING: PESAPAP_SALT not set; using a demo salt. Set it as an env var and keep it OUT of the repo.")
        s = "demo-salt-change-me"
    return s


def _hash_phone(p, salt):
    return hashlib.sha256((salt + p).encode()).hexdigest()[:16]


def _normalise_phone(p):
    if not isinstance(p, str):
        return None
    d = re.sub(r"\D", "", p)
    if d.startswith("254") and len(d) == 12:
        return "+" + d
    if d.startswith("0") and len(d) == 10:
        return "+254" + d[1:]
    return None


def clean_users(df):
    log, df, salt = [], df.copy(), _salt()
    n = len(df)
    df = df.drop_duplicates("user_id", keep="first")
    _log(log, "duplicate_users_removed", n - len(df), "Same user_id repeated; keep first record (uniqueness)")

    raw = df["channel"].copy()
    df["channel"] = df["channel"].astype(str).str.strip().str.lower().map(CHANNEL_MAP)
    _log(log, "channel_standardised", (df["channel"] != raw).sum(), "Spelling/case variants mapped to 5 canonical channels (consistency)")
    _log(log, "channel_unmapped_dropped", df["channel"].isna().sum(), "Channel not in the canonical list cannot be attributed")
    df = df.dropna(subset=["channel"])

    _log(log, "county_missing_to_Unknown", df["county"].isna().sum(), "Keep the user; label Unknown rather than impute a guess (completeness)")
    df["county"] = df["county"].fillna("Unknown").str.strip().str.title()

    bad_age = ~df["age"].between(18, 70) & df["age"].notna()
    _log(log, "age_invalid_to_null", bad_age.sum(), "Age outside 18-70 is impossible for registered adults (validity)")
    df.loc[bad_age, "age"] = np.nan
    df["age_band"] = pd.cut(df["age"], [17, 24, 34, 44, 54, 70], labels=["18-24", "25-34", "35-44", "45-54", "55-70"]).astype(object)
    df["age_band"] = df["age_band"].fillna("Unknown")

    phone = df["phone_number"].apply(_normalise_phone)
    _log(log, "phone_invalid_flagged", phone.isna().sum(), "Truncated numbers cannot be normalised; hash is NULL (validity)")
    df["phone_hash"] = phone.apply(lambda p: _hash_phone(p, salt) if isinstance(p, str) else None)
    df = df.drop(columns=["phone_number", "age"])
    _log(log, "phone_pseudonymised_and_dropped", len(df), "Salted SHA-256 (first 16 hex); raw number and exact age removed (privacy, Section 3.23)")

    df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce")
    fut = df["signup_date"].isna() | (df["signup_date"] > CUTOFF)
    _log(log, "bad_signup_date_dropped", fut.sum(), "Unparseable or future signup date (timeliness)")
    df = df[~fut]
    return df.reset_index(drop=True), pd.DataFrame(log, columns=["rule", "rows_affected", "justification"])


def clean_transactions(df, users_clean):
    log, df = [], df.copy()
    n = len(df)
    df = df.drop_duplicates("txn_id", keep="first")
    _log(log, "duplicate_txns_removed", n - len(df), "Same txn_id repeated (uniqueness)")

    raw = df["txn_type"].copy()
    df["txn_type"] = df["txn_type"].astype(str).str.strip().str.lower().map(TYPE_MAP)
    _log(log, "txn_type_standardised", (df["txn_type"] != raw).sum(), "Case/format variants mapped to canonical codes (consistency)")
    _log(log, "txn_type_unmapped_dropped", df["txn_type"].isna().sum(), "Unknown transaction type")
    df = df.dropna(subset=["txn_type"])

    df["txn_date"] = pd.to_datetime(df["txn_date"], errors="coerce")
    fut = df["txn_date"].isna() | (df["txn_date"] > CUTOFF)
    _log(log, "future_dated_dropped", fut.sum(), "Date after data cutoff is impossible (timeliness)")
    df = df[~fut]

    neg = df["amount_kes"] <= 0
    _log(log, "non_positive_amount_dropped", neg.sum(),
         "Dropped, not sign-flipped: sign cannot be verified, share is <1%, and genuine refunds are already status='reversed'")
    df = df[~neg]
    big = df["amount_kes"] > MAX_TXN_KES
    _log(log, "amount_over_limit_dropped", big.sum(), f"Above the KES {MAX_TXN_KES:,} per-txn ceiling: decimal-shift errors (accuracy)")
    df = df[~big]

    lg = np.log(df["amount_kes"])
    z = (lg - lg.groupby(df["txn_type"]).transform("mean")) / lg.groupby(df["txn_type"]).transform("std")
    out = z > 4
    _log(log, "amount_outlier_dropped", out.sum(), "log-amount z-score > 4 within txn_type: decimal-shift errors that pass the ceiling (accuracy)")
    df = df[~out]
    bad_fee = (df["fee_kes"] < 0) | (df["fee_kes"] > df["amount_kes"])
    _log(log, "fee_invalid_dropped", bad_fee.sum(), "Fee negative or larger than the amount (accuracy)")
    df = df[~bad_fee]

    orphan = ~df["user_id"].isin(users_clean["user_id"])
    _log(log, "orphan_user_dropped", orphan.sum(), "user_id not in users: breaks referential integrity")
    df = df[~orphan]

    df = df.merge(users_clean[["user_id", "signup_date"]], on="user_id")
    pre = df["txn_date"] < df["signup_date"]
    _log(log, "txn_before_signup_dropped", pre.sum(), "Transaction precedes the user's signup (timeliness/logic)")
    df = df[~pre].drop(columns="signup_date")
    return df.reset_index(drop=True), pd.DataFrame(log, columns=["rule", "rows_affected", "justification"])
