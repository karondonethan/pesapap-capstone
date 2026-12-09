"""One command: python run_all.py  -> generates data, cleans, loads SQLite, saves cleaning logs."""
import pandas as pd
from pathlib import Path
from src import generate_data, clean, load_sqlite

ROOT = Path(__file__).parent
raw, cln, out = ROOT / "data/raw", ROOT / "data/clean", ROOT / "outputs"
for p in (cln, out):
    p.mkdir(parents=True, exist_ok=True)

generate_data.main()
users = pd.read_csv(raw / "users.csv", dtype={"phone_number": str})  # keep leading zeros
txns, costs = (pd.read_csv(raw / f) for f in ("transactions.csv", "channel_costs.csv"))
users_c, ulog = clean.clean_users(users)
txns_c, tlog = clean.clean_transactions(txns, users_c)
costs["month"] = costs["month"].astype(str)

ulog.assign(table="users").pipe(lambda d: pd.concat([d, tlog.assign(table="transactions")])).to_csv(out / "cleaning_log.csv", index=False)
users_c.to_csv(cln / "users_clean.csv", index=False); txns_c.to_csv(cln / "transactions_clean.csv", index=False)
load_sqlite.load(users_c, txns_c, costs)
print(f"\nclean users={len(users_c):,}  clean txns={len(txns_c):,}\n"); print(pd.concat([ulog, tlog]).to_string(index=False))
