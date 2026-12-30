"""Step 4 of the pipeline: export the dashboard's data.

The dashboard runs on Streamlit Community Cloud, which cannot see the local
warehouse. So we export the small mart tables (a few MB) to Parquet files inside
the repository, and the dashboard reads those.

Privacy: host names are left out on purpose. Hosts are private individuals,
so the public dashboard identifies them only by Inside Airbnb's host ID.

Usage (from the repository root, after `dbt build`):
    python src/export.py
"""

import shutil

import duckdb

from config import DB_PATH, LANDING_DIR, ROOT

OUT_DIR = ROOT / "dashboard" / "data"

EXPORTS = {
    "snapshot_summary": "select * from marts.mart_snapshot_summary",
    "district_snapshot": "select * from marts.mart_district_snapshot",
    "host_health": "select * exclude (host_name) from marts.mart_host_health",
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


if __name__ == "__main__":
    main()
