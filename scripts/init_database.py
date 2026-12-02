"""Initialize the PostgreSQL schema and Taipei City district lookup rows."""
from __future__ import annotations

import os
from pathlib import Path

import psycopg

DISTRICTS = [
    "北投區", "士林區", "內湖區", "南港區",
    "松山區", "信義區", "中山區", "大同區",
    "中正區", "萬華區", "大安區", "文山區",
]


def main() -> None:
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise SystemExit("Set DATABASE_URL before initializing the database.")
    schema = Path("database/schema.sql").read_text(encoding="utf-8")
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(schema)
            cur.executemany(
                """INSERT INTO districts (district_id, district_name)
                   VALUES (%s, %s)
                   ON CONFLICT (district_id) DO UPDATE
                   SET district_name = EXCLUDED.district_name""",
                [(i, name) for i, name in enumerate(DISTRICTS, start=1)],
            )
    print("Database schema initialized; 12 Taipei districts upserted.")


if __name__ == "__main__":
    main()
