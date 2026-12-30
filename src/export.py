"""Step 4 of the pipeline: export the dashboard's data.

The dashboard runs on Streamlit Community Cloud, which cannot see the local
warehouse. So we export the small mart tables (a few MB) to Parquet files inside
the repository, and the dashboard reads those.

It also writes pipeline_run.json, the date of the latest run, so the dashboard
can show when it last checked for new data.

Privacy: host names are never stored (see DROP_COLUMNS in config.py). Hosts are
private individuals, so the dashboard identifies them only by Inside Airbnb's host ID.

Usage (from the repository root, after `dbt build`):
    python src/export.py
"""

import json
import shutil
from datetime import datetime, timezone

import duckdb

from config import DB_PATH, LANDING_DIR, ROOT

OUT_DIR = ROOT / "dashboard" / "data"

EXPORTS = {
    "snapshot_summary": "select * from marts.mart_snapshot_summary",
    "district_snapshot": "select * from marts.mart_district_snapshot",
    "host_health": "select * from marts.mart_host_health",
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)
    for name, query in EXPORTS.items():
        dest = OUT_DIR / f"{name}.parquet"
        con.execute(f"COPY ({query}) TO '{dest.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
        rows = con.execute(f"SELECT count(*) FROM read_parquet('{dest.as_posix()}')").fetchone()[0]
        print(f"  {name}: {rows:,} rows -> {dest.relative_to(ROOT)}")
    con.close()

    geo = LANDING_DIR / "neighbourhoods.geojson"
    shutil.copy(geo, OUT_DIR / "districts.geojson")
    print(f"  districts.geojson -> {(OUT_DIR / 'districts.geojson').relative_to(ROOT)}")

    run = {"checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%d")}
    (OUT_DIR / "pipeline_run.json").write_text(json.dumps(run) + "\n")
    print(f"  pipeline_run.json -> checked_at {run['checked_at']}")


if __name__ == "__main__":
    main()
