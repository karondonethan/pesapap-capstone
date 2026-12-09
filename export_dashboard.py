"""Writes tidy CSVs for Looker Studio (grain noted per file). Run after run_all.py:  python export_dashboard.py"""
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
OUT = ROOT / "outputs"; OUT.mkdir(exist_ok=True)
CUTOFF = pd.Timestamp("2026-06-30")
con = sqlite3.connect(ROOT / "data" / "pesapap.db")
users = pd.read_sql("SELECT user_id, signup_date, channel FROM users", con, parse_dates=["signup_date"])
txn = pd.read_sql("SELECT * FROM transactions WHERE status = 'success'", con, parse_dates=["txn_date"])
ok = txn.merge(users, on="user_id")
ok["month"] = ok.txn_date.dt.to_period("M").dt.to_timestamp()
ok["day"] = (ok.txn_date - ok.signup_date).dt.days

# File 1, grain = month x channel: activity + retention cohort fields (all additive)
act = ok.groupby(["month", "channel"]).agg(mau=("user_id", "nunique"), txns=("txn_id", "count"),
                                           value_kes=("amount_kes", "sum"), fee_kes=("fee_kes", "sum")).reset_index()
u = users.assign(month=users.signup_date.dt.to_period("M").dt.to_timestamp())
u["mature"] = ((CUTOFF - u.signup_date).dt.days >= 59).astype(int)
ret_ids = set(ok[(ok.day >= 30) & (ok.day <= 59)].user_id)
w1_ids = set(ok[ok.day <= 7].user_id)
u["retained_30d"] = (u.user_id.isin(ret_ids) & (u.mature == 1)).astype(int)
u["active_week1"] = (u.user_id.isin(w1_ids) & (u.mature == 1)).astype(int)
coh = u.groupby(["month", "channel"]).agg(signups=("user_id", "size"), mature_users=("mature", "sum"),
                                          retained_30d=("retained_30d", "sum"), active_week1=("active_week1", "sum")).reset_index()
m = act.merge(coh, on=["month", "channel"], how="outer").fillna(0)
m["month"] = m.month.dt.strftime("%Y-%m-%d")
m.to_csv(OUT / "dashboard_monthly_channel.csv", index=False)

# File 2, grain = month x channel x txn_type (all additive)
t = ok.groupby(["month", "channel", "txn_type"]).agg(txns=("txn_id", "count"), value_kes=("amount_kes", "sum"),
                                                     fee_kes=("fee_kes", "sum")).reset_index()
t["month"] = t.month.dt.strftime("%Y-%m-%d")
t.to_csv(OUT / "dashboard_by_type.csv", index=False)
print(m.shape, t.shape); print(m.head(3).to_string()); print(t.head(3).to_string())
r = m.groupby("channel")[["mature_users", "retained_30d"]].sum(); print((r.retained_30d / r.mature_users * 100).round(1))
