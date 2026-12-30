"""Save and restore the landing zone between automated runs.

Inside Airbnb only keeps about the last 12 months of snapshots online, so the
pipeline must keep its own copy of every snapshot it has loaded. On GitHub
Actions each run starts on an empty machine, so the landing zone is packed into
one archive and stored as an asset of a GitHub Release, then unpacked at the
start of the next run. Storage (the Release) is kept apart from compute (the
runner), the same split a cloud warehouse makes.

Before packing, any file that still has private columns (see DROP_COLUMNS in
config.py) is rewritten without them, because the archive is public.

Usage (from the repository root):
    python src/state.py pack      # data/landing -> data/state.tar.gz
    python src/state.py unpack    # data/state.tar.gz -> data/landing
"""

import sys
import tarfile

import duckdb

from config import DROP_COLUMNS, LANDING_DIR, ROOT
from extract import write_parquet

ARCHIVE = ROOT / "data" / "state.tar.gz"


def strip_private_columns() -> int:
    """Rewrite landing files that were written before DROP_COLUMNS existed."""
    fixed = 0
    for table, drop in DROP_COLUMNS.items():
        for path in sorted((LANDING_DIR / table).glob("*/*.parquet")):
            source = f"read_parquet('{path.as_posix()}')"
            columns = {r[0] for r in duckdb.sql(f"DESCRIBE SELECT * FROM {source}").fetchall()}
            if columns & set(drop):
                write_parquet(source, path, table)
                fixed += 1
    return fixed


def pack() -> None:
    if not LANDING_DIR.exists():
        sys.exit("Nothing to pack: data/landing does not exist. Run src/pipeline.py first.")
    fixed = strip_private_columns()
    if fixed:
        print(f"Removed private columns from {fixed} file(s)")
    tmp = ARCHIVE.with_suffix(".part")
    with tarfile.open(tmp, "w:gz") as tar:
        tar.add(LANDING_DIR, arcname="landing")
    tmp.replace(ARCHIVE)
    print(f"Packed {ARCHIVE.relative_to(ROOT)} ({ARCHIVE.stat().st_size / 1e6:.1f} MB)")


def unpack() -> None:
    if not ARCHIVE.exists():
        sys.exit(f"{ARCHIVE.relative_to(ROOT)} not found")
    with tarfile.open(ARCHIVE) as tar:
        tar.extractall(ARCHIVE.parent, filter="data")  # "data" filter blocks unsafe paths
    snapshots = sorted(p.name for p in (LANDING_DIR / "listings").glob("snapshot_date=*"))
    print(f"Restored {len(snapshots)} snapshot(s): {', '.join(s.split('=')[1] for s in snapshots)}")


if __name__ == "__main__":
    commands = {"pack": pack, "unpack": unpack}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit("Usage: python src/state.py pack|unpack")
    commands[sys.argv[1]]()
