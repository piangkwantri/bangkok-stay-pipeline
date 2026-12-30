"""Run the whole ingestion: discover -> extract new snapshots -> refresh DuckDB.

Usage (from the repository root):
    python src/pipeline.py              # normal run, only new snapshots are downloaded
    python src/pipeline.py --keep-raw   # also keep the downloaded CSV files in data/raw
"""

import argparse
import sys

from discover import discover_snapshots
from extract import extract_snapshot, is_extracted
from load import connect, ensure_log, log_snapshot, refresh_raw_views, save_log


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep-raw", action="store_true", help="keep downloaded CSV files")
    args = parser.parse_args()

    snapshots = discover_snapshots()
    print(f"Found {len(snapshots)} Bangkok snapshot(s): {', '.join(snapshots)}")

    new = [s for s in snapshots if not is_extracted(s)]
    if not new:
        print("Nothing new to download.")

    con = connect()
    ensure_log(con)
    for snapshot in new:
        print(f"\nSnapshot {snapshot}")
        counts = extract_snapshot(snapshot, keep_raw=args.keep_raw)
        log_snapshot(con, snapshot, counts)
    save_log(con)

    refresh_raw_views(con)

    print("\nRows per snapshot:")
    for row in con.execute(
        """
        SELECT snapshot_date, count(*) AS listings
        FROM raw.listings GROUP BY 1 ORDER BY 1
        """
    ).fetchall():
        print(f"  {row[0]}  {row[1]:>8,} listings")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
