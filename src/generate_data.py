"""
PesaPap synthetic data generator (Capstone 6A, Track B).

Produces data/raw/users.csv, transactions.csv, channel_costs.csv.
SYNTHETIC DATA: no real person is represented. Fixed seed => reproducible.

Planted signal (so the analysis has something real to find):
  * Referral users churn least, Paid Social users churn most.
  * Users who transact in their first 7 days churn less (activation effect).
Planted dirt (one or more issues per quality dimension), see DIRT_LOG at bottom.
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 2026
N_USERS = 8000
START, CUTOFF = pd.Timestamp("2025-01-01"), pd.Timestamp("2026-06-30")
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"

rng = np.random.default_rng(SEED)

CHANNELS = ["Referral", "Agent Network", "Organic", "SMS Campaign", "Paid Social"]
CH_P = [0.15, 0.20, 0.25, 0.20, 0.20]
CH_HAZARD = {"Referral": 0.55, "Agent Network": 0.75, "Organic": 1.0, "SMS Campaign": 1.2, "Paid Social": 1.5}
CH_LAG = {"Referral": 3, "Agent Network": 4, "Organic": 6, "SMS Campaign": 8, "Paid Social": 9}   # mean days to 1st txn
CH_CPA = {"Referral": 80, "Agent Network": 150, "Organic": 0, "SMS Campaign": 120, "Paid Social": 260}  # KES per signup

COUNTIES = ["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Uasin Gishu", "Kiambu", "Machakos", "Kakamega",
            "Meru", "Nyeri", "Kisii", "Kajiado", "Garissa", "Turkana", "Embu", "Kericho"]
CO_P = np.array([22, 9, 7, 8, 5, 10, 6, 5, 5, 4, 4, 4, 3, 2, 3, 3], float); CO_P /= CO_P.sum()
DEVICES, DEV_P = ["Android", "iOS", "Feature phone"], [0.62, 0.08, 0.30]
AGE_BANDS = [(18, 24), (25, 34), (35, 44), (45, 54), (55, 70)]
AGE_P = [0.25, 0.38, 0.22, 0.10, 0.05]

TXN_TYPES = ["p2p_transfer", "cash_out", "merchant_pay", "bill_payment", "airtime", "savings_deposit"]
TYPE_P = [0.30, 0.18, 0.20, 0.10, 0.17, 0.05]
TYPE_MEDIAN = {"p2p_transfer": 1500, "cash_out": 3000, "merchant_pay": 800,
               "bill_payment": 2500, "airtime": 100, "savings_deposit": 500}
TYPE_FEE = {"p2p_transfer": 0.008, "cash_out": 0.011, "merchant_pay": 0.005,
            "bill_payment": 0.004, "airtime": 0.0, "savings_deposit": 0.0}


def make_users():
    uid = [f"U{i:05d}" for i in range(1, N_USERS + 1)]
    days = (CUTOFF - START).days
    # signups grow over time (product growth)
    signup = START + pd.to_timedelta((days * rng.beta(1.4, 1.0, N_USERS)).astype(int), unit="D")
    ch = rng.choice(CHANNELS, N_USERS, p=CH_P)
    band_idx = rng.choice(len(AGE_BANDS), N_USERS, p=AGE_P)
    age = np.array([rng.integers(*AGE_BANDS[i]) for i in band_idx])
    phone = ["07" + str(rng.choice([1, 2, 4, 5, 7, 9])) + "".join(map(str, rng.integers(0, 10, 7))) for _ in uid]
    return pd.DataFrame({
        "user_id": uid, "phone_number": phone, "signup_date": signup.normalize(), "channel": ch,
        "county": rng.choice(COUNTIES, N_USERS, p=CO_P), "device": rng.choice(DEVICES, N_USERS, p=DEV_P), "age": age,
    })


def make_transactions(users):
    rows = []
    for u in users.itertuples():
        lag = int(min(rng.exponential(CH_LAG[u.channel]), 28))
        first = u.signup_date + pd.Timedelta(days=lag)
        if rng.random() > 0.92 or first > CUTOFF:            # never activates
            continue
        activated_w1 = lag <= 7
        hazard = 0.30 * CH_HAZARD[u.channel] * (0.7 if activated_w1 else 1.0)
        hazard = min(hazard, 0.9)
        k = 0
        while True:
            start = u.signup_date + pd.Timedelta(days=30 * k)
            if start > CUTOFF:
                break
            n = 1 + rng.poisson(2.2 if u.device != "Feature phone" else 1.4)
            if k == 0:
                offs = np.concatenate([[lag], rng.integers(lag, 30, n - 1)]) if n > 1 else [lag]
            else:
                offs = rng.integers(0, 30, n)
            for o in offs:
                d = u.signup_date + pd.Timedelta(days=30 * k + int(o))
                if d <= CUTOFF:
                    rows.append((u.user_id, d))
            if rng.random() < hazard:
                break
            k += 1
    t = pd.DataFrame(rows, columns=["user_id", "txn_date"])
    t["txn_type"] = rng.choice(TXN_TYPES, len(t), p=TYPE_P)
    med = t["txn_type"].map(TYPE_MEDIAN).values
    t["amount_kes"] = np.round(rng.lognormal(np.log(med), 0.9), 0).clip(10, 150000)
    t["fee_kes"] = np.round(t["amount_kes"] * t["txn_type"].map(TYPE_FEE), 0)
    t["status"] = rng.choice(["success", "failed", "reversed"], len(t), p=[0.955, 0.035, 0.01])
    t = t.sort_values("txn_date").reset_index(drop=True)
    t.insert(0, "txn_id", [f"T{i:07d}" for i in range(1, len(t) + 1)])
    return t


def make_costs(users):
    m = pd.period_range(START, CUTOFF, freq="M")
    signups = (users.assign(month=users.signup_date.dt.to_period("M"))
               .groupby(["month", "channel"]).size().rename("signups").reset_index())
    signups["spend_kes"] = signups.apply(lambda r: r.signups * CH_CPA[r.channel] * rng.uniform(0.9, 1.1), axis=1).round(0)
    signups["month"] = signups["month"].dt.to_timestamp().dt.strftime("%Y-%m-01")
    return signups[["month", "channel", "spend_kes"]]


def inject_dirt(users, txns):
    n_u, n_t = len(users), len(txns)
    u, t = users.copy(), txns.copy()
    u["age"] = u["age"].astype("float")
    # COMPLETENESS
    u.loc[rng.choice(n_u, int(.04 * n_u), replace=False), "county"] = np.nan
    u.loc[rng.choice(n_u, int(.03 * n_u), replace=False), "age"] = np.nan
    # VALIDITY
    bad = rng.choice(n_u, 25, replace=False); u.loc[bad[:12], "age"] = -1; u.loc[bad[12:], "age"] = 150
    t.loc[rng.choice(n_t, int(.005 * n_t), replace=False), "amount_kes"] *= -1
    ph = rng.choice(n_u, 60, replace=False); u["phone_number"] = u["phone_number"].astype(object)
    u.loc[ph, "phone_number"] = u.loc[ph, "phone_number"].str[:6]            # truncated numbers
    # ACCURACY
    t.loc[rng.choice(n_t, int(.002 * n_t), replace=False), "amount_kes"] *= 1000   # decimal-shift outliers
    # CONSISTENCY
    ch_var = {"Referral": ["referral", "REFERRAL", "Referal"], "Paid Social": ["paid social", "Paid_Social", "paid-social"],
              "SMS Campaign": ["sms campaign", "SMS"], "Agent Network": ["agent network", "Agent"], "Organic": ["organic", "ORGANIC"]}
    idx = rng.choice(n_u, int(.12 * n_u), replace=False)
    u.loc[idx, "channel"] = [rng.choice(ch_var[c]) for c in u.loc[idx, "channel"]]
    u["phone_number"] = u["phone_number"].astype(object)
    p2 = rng.choice(n_u, int(.25 * n_u), replace=False)
    u.loc[p2, "phone_number"] = u.loc[p2, "phone_number"].apply(lambda p: "+254" + p[1:] if isinstance(p, str) and len(p) == 10 else p)
    t["txn_type"] = t["txn_type"].astype(object)
    ci = rng.choice(n_t, int(.03 * n_t), replace=False)
    t.loc[ci, "txn_type"] = [rng.choice(["P2P Transfer", "CASH_OUT", "Merchant Pay"]) for _ in ci]
    # UNIQUENESS
    t = pd.concat([t, t.sample(int(.01 * n_t), random_state=SEED)], ignore_index=True)
    u = pd.concat([u, u.sample(40, random_state=SEED)], ignore_index=True)
    # TIMELINESS
    t["txn_date"] = pd.to_datetime(t["txn_date"])
    fut = rng.choice(len(t), 150, replace=False); t.loc[fut, "txn_date"] = pd.Timestamp("2027-03-15")
    pre = rng.choice(len(t), 200, replace=False)
    t.loc[pre, "txn_date"] = pd.Timestamp("2024-06-01")   # before the product existed / before signup
    # orphans (referential integrity)
    t.loc[rng.choice(len(t), 30, replace=False), "user_id"] = "U99999"
    t = t.sample(frac=1, random_state=SEED).reset_index(drop=True)
    u["signup_date"] = u["signup_date"].dt.strftime("%Y-%m-%d")
    t["txn_date"] = t["txn_date"].dt.strftime("%Y-%m-%d")
    return u, t


DIRT_LOG = """Dimension     | Injected issue
Completeness  | ~4% county missing, ~3% age missing
Validity      | negative amounts, age -1/150, truncated phone numbers
Accuracy      | ~0.2% amounts x1000 (decimal shift)
Consistency   | channel spellings, phone formats (07.. vs +254..), txn_type casing
Uniqueness    | ~1% duplicate txn rows, 40 duplicate user rows
Timeliness    | 150 future-dated txns, 200 txns before product launch/signup
Integrity     | 30 txns with user_id not in users (orphans)"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    users = make_users()
    txns = make_transactions(users)
    costs = make_costs(users)
    u, t = inject_dirt(users, txns)
    u.to_csv(OUT / "users.csv", index=False)
    t.to_csv(OUT / "transactions.csv", index=False)
    costs.to_csv(OUT / "channel_costs.csv", index=False)
    print(f"users={len(u):,}  transactions={len(t):,}  channel_costs={len(costs):,}\n{DIRT_LOG}")


if __name__ == "__main__":
    main()
