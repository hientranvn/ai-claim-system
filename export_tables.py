"""Export every table of the claim database to CSV files (open them in Excel or Power BI).

Run:  python export_tables.py      -> folder exports/ with one CSV per table
"""
import sqlite3
from pathlib import Path

import pandas as pd

from shared.config import DB_PATH

OUT = Path(__file__).parent / "exports"
OUT.mkdir(exist_ok=True)
with sqlite3.connect(DB_PATH) as conn:
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    for t in tables:
        df = pd.read_sql_query(f"SELECT * FROM {t}", conn)
        if t == "otp_codes":   # never export the code hashes
            df = df.drop(columns=["code_hash", "salt"])
        df.to_csv(OUT / f"{t}.csv", index=False, encoding="utf-8-sig")
        print(f"{t:<14} {len(df):>5} rows -> exports/{t}.csv")
