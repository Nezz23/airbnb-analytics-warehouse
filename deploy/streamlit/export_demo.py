"""Export the tables the dashboard reads into a small DuckDB file for the hosted demo.

The full warehouse (data/warehouse.duckdb, ~200 MB) is built from 1.5 GB of raw snapshots and is not
committed. The hosted app on Streamlit Community Cloud reads demo/warehouse.duckdb instead: the gold tables
the dashboard queries, plus the four silver.stg_listings columns the map needs. Nothing is recomputed, so
every number in the demo is the warehouse's own.

    uv run python deploy/streamlit/export_demo.py
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "warehouse.duckdb"
DEMO = ROOT / "demo"


def gold_tables_used() -> list[str]:
    sql = (ROOT / "dashboard" / "queries.py").read_text()
    return sorted(set(re.findall(r"\bgold\.([a-z_0-9]+)", sql)))


def main() -> None:
    DEMO.mkdir(exist_ok=True)
    target = DEMO / "warehouse.duckdb"
    target.unlink(missing_ok=True)
    con = duckdb.connect(str(target))
    con.execute(f"attach '{SOURCE}' as src (read_only)")
    con.execute("create schema gold")
    con.execute("create schema silver")
    for table in gold_tables_used():
        con.execute(f"create table gold.{table} as select * from src.gold.{table}")
    con.execute(
        """create table silver.stg_listings as
           select listing_id, snapshot_date, latitude, longitude from src.silver.stg_listings"""
    )
    con.execute("detach src")
    con.close()
    (DEMO / "quality").mkdir(exist_ok=True)
    history = ROOT / "data" / "quality" / "test_history.jsonl"
    if history.exists():
        shutil.copy(history, DEMO / "quality" / "test_history.jsonl")
    print(f"wrote {target} ({target.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
