"""
Loads the feature-engineered churn dataset into a local SQLite database so
churn_analysis.sql / business_queries.sql can be run with any standard SQL
client (or `sqlite3 churn.db < sql/churn_analysis.sql`).

Run:
    python sql/load_to_sqlite.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "processed" / "churn_features.csv"
DB_PATH = ROOT / "data" / "processed" / "churn.db"


def main():
    df = pd.read_csv(CSV_PATH)
    conn = sqlite3.connect(DB_PATH)
    df.to_sql("customers", conn, if_exists="replace", index=False)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_contract ON customers(Contract)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_state ON customers(State)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_churn ON customers(Churn)")
    conn.commit()
    n = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    print(f"Loaded {n:,} rows into {DB_PATH} (table: customers)")
    conn.close()


if __name__ == "__main__":
    main()
