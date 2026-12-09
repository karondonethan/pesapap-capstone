"""Load clean tables into SQLite with PK, FK and indexes."""
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "pesapap.db"

SCHEMA = """
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS transactions; DROP TABLE IF EXISTS channel_costs; DROP TABLE IF EXISTS users;
CREATE TABLE users (
  user_id TEXT PRIMARY KEY, signup_date TEXT NOT NULL, channel TEXT NOT NULL,
  county TEXT, device TEXT, age_band TEXT, phone_hash TEXT);
CREATE TABLE transactions (
  txn_id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(user_id), txn_date TEXT NOT NULL,
  txn_type TEXT NOT NULL, amount_kes REAL NOT NULL CHECK (amount_kes > 0), fee_kes REAL NOT NULL, status TEXT NOT NULL);
CREATE TABLE channel_costs (month TEXT, channel TEXT, spend_kes REAL, PRIMARY KEY (month, channel));
CREATE INDEX idx_txn_user ON transactions(user_id);
CREATE INDEX idx_txn_date ON transactions(txn_date);
CREATE INDEX idx_users_channel ON users(channel);
"""


def load(users, txns, costs):
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    u = users.assign(signup_date=users["signup_date"].dt.strftime("%Y-%m-%d"))
    t = txns.assign(txn_date=txns["txn_date"].dt.strftime("%Y-%m-%d"))
    u[["user_id", "signup_date", "channel", "county", "device", "age_band", "phone_hash"]].to_sql("users", con, if_exists="append", index=False)
    t[["txn_id", "user_id", "txn_date", "txn_type", "amount_kes", "fee_kes", "status"]].to_sql("transactions", con, if_exists="append", index=False)
    costs.to_sql("channel_costs", con, if_exists="append", index=False)
    con.commit(); con.close()
