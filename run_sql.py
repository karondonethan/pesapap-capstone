"""Run every sql/*.sql file against data/pesapap.db and print results."""
import sqlite3, pandas as pd
from pathlib import Path
con = sqlite3.connect(Path(__file__).parent / "data/pesapap.db")
for f in sorted((Path(__file__).parent / "sql").glob("*.sql")):
    print(f"\n=== {f.name} ===\n{pd.read_sql(f.read_text(), con).to_string(index=False)}")
