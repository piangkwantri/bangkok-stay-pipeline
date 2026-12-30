"""Step 2 of the pipeline: download new snapshots and convert them to Parquet.

Incremental: a snapshot whose Parquet files already exist is skipped.
Safe to re-run: files are written to a temporary name first and only renamed
when complete, so a crash never leaves a half-written file behind.
"""

import shutil
import time
from pathlib import Path

import duckdb
import requests

from config import BASE_URL, CITY_PATH, DROP_COLUMNS, FILES, GEOJSON, LANDING_DIR, RAW_DIR

HEADERS = {"User-Agent": "bangkok-stay-pipeline (student portfolio project)"}


def download(url: str, dest: Path, retries: int = 3) -> None:
    """Stream a file to disk, retrying on network errors."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, headers=HEADERS, stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1 << 20):
                        f.write(chunk)
            tmp.rename(dest)
            return
        except requests.RequestException as e:
            if attempt == retries:
                raise
            print(f"    retry {attempt}/{retries - 1} after error: {e}")
            time.sleep(5 * attempt)


def landing_file(table: str, snapshot: str) -> Path:
    # Hive-style folders (snapshot_date=...) let DuckDB add the date as a column automatically
    return LANDING_DIR / table / f"snapshot_date={snapshot}" / "part-0.parquet"


def is_extracted(snapshot: str) -> bool:
    return all(landing_file(t, snapshot).exists() for t in FILES)


def write_parquet(source_sql: str, dest: Path, table: str) -> int:
    """Write a query result to Parquet, leaving out the private columns in DROP_COLUMNS.
    Writes to a temporary name first, so dest is either complete or untouched."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".parquet.part")
    con = duckdb.connect()
    columns = [row[0] for row in con.execute(f"DESCRIBE SELECT * FROM {source_sql}").fetchall()]
    keep = [c for c in columns if c not in DROP_COLUMNS.get(table, [])]
    select = ", ".join('"' + c.replace('"', '""') + '"' for c in keep)
    con.execute(
        f"COPY (SELECT {select} FROM {source_sql}) TO '{tmp.as_posix()}' (FORMAT parquet, COMPRESSION zstd)"
    )
    rows = con.execute(f"SELECT count(*) FROM read_parquet('{tmp.as_posix()}')").fetchone()[0]
    con.close()
    tmp.replace(dest)
    return rows


def csv_to_parquet(src: Path, dest: Path, table: str) -> int:
    """Convert one CSV (plain or .gz) to Parquet. Every column is kept as text here;
    types are fixed later in dbt, so a format change in the source can't break loading."""
    source = (
        f"read_csv('{src.as_posix()}', all_varchar = true, header = true, "
        f"quote = '\"', escape = '\"', max_line_size = 10000000)"
    )
    return write_parquet(source, dest, table)


def extract_snapshot(snapshot: str, keep_raw: bool = False) -> dict[str, int]:
    """Download one snapshot and write its Parquet files. Returns row counts per table."""
    base = f"{BASE_URL}/{CITY_PATH}/{snapshot}"
    raw_dir = RAW_DIR / snapshot
    counts = {}
    for table, path in FILES.items():
        dest = landing_file(table, snapshot)
        if dest.exists():
            continue
        raw = raw_dir / Path(path).name
        print(f"  downloading {table} ...")
        download(f"{base}/{path}", raw)
        counts[table] = csv_to_parquet(raw, dest, table)
        print(f"  {table}: {counts[table]:,} rows -> {dest.relative_to(LANDING_DIR.parent.parent)}")

    # The district boundaries are only needed once, for the map in the dashboard
    geo = LANDING_DIR / "neighbourhoods.geojson"
    if not geo.exists():
        download(f"{base}/{GEOJSON}", geo)

    if not keep_raw:
        shutil.rmtree(raw_dir, ignore_errors=True)
    return counts
