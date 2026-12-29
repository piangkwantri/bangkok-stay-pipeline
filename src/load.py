"""Step 3 of the pipeline: expose the Parquet files inside DuckDB.

The raw layer is a set of views over the Parquet folders, so it always shows
every snapshot that has been extracted, with no copying. `union_by_name` lets
snapshots with slightly different columns sit in one table.

An ingestion_log table records what was loaded and when. It is the pipeline's
own audit trail, and the first thing to check when numbers look wrong.
"""

import duckdb

from config import DB_PATH, FILES, LANDING_DIR


def connect() -> duckdb.DuckDBPyConnection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(DB_PATH))


def refresh_raw_views(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for table in FILES:
        pattern = (LANDING_DIR / table / "*" / "*.parquet").as_posix()
        con.execute(
            f"""
            CREATE OR REPLACE VIEW raw.{table} AS
            SELECT * FROM read_parquet('{pattern}', hive_partitioning = true, union_by_name = true)
            """
        )


def ensure_log(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ingestion_log (
            snapshot_date DATE,
            table_name    VARCHAR,
            row_count     BIGINT,
            loaded_at     TIMESTAMP DEFAULT current_timestamp,
            PRIMARY KEY (snapshot_date, table_name)
        )
        """
    )


def log_snapshot(con: duckdb.DuckDBPyConnection, snapshot: str, counts: dict[str, int]) -> None:
    # INSERT OR REPLACE keeps exactly one row per snapshot and table, however often we re-run
    for table, rows in counts.items():
        con.execute(
            "INSERT OR REPLACE INTO ingestion_log (snapshot_date, table_name, row_count, loaded_at) "
            "VALUES (?, ?, ?, current_timestamp)",
            [snapshot, table, rows],
        )
