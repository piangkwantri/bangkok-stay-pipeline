"""Settings for the Bangkok short-stay pipeline.

Every path is relative to the repository root, so the scripts work the same
on your laptop and on GitHub Actions.
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Where Inside Airbnb lists its datasets, and where the Bangkok files live.
# BASE_URL can be overridden with an environment variable (used for testing).
INDEX_URL = os.environ.get("IA_INDEX_URL", "https://insideairbnb.com/get-the-data/")
BASE_URL = os.environ.get("IA_BASE_URL", "https://data.insideairbnb.com")
CITY_PATH = "thailand/central-thailand/bangkok"

# Files we ingest from every snapshot: table name -> path inside the snapshot.
# calendar.csv.gz is skipped on purpose: it is very large (every listing x 365 days).
FILES = {
    "listings": "data/listings.csv.gz",
    "reviews": "data/reviews.csv.gz",
    "neighbourhoods": "visualisations/neighbourhoods.csv",
}
GEOJSON = "visualisations/neighbourhoods.geojson"

# Columns about private people that no model uses. They are dropped when a file
# is converted to Parquet, so names and free text are never stored or published.
DROP_COLUMNS = {
    "listings": ["host_name", "host_about", "host_url", "host_picture_url", "host_thumbnail_url"],
    "reviews": ["reviewer_name", "comments"],
}

# Local folders (all ignored by git, see .gitignore)
RAW_DIR = ROOT / "data" / "raw"          # files exactly as downloaded
LANDING_DIR = ROOT / "data" / "landing"  # same data as Parquet, partitioned by snapshot
DB_PATH = ROOT / "data" / "warehouse.duckdb"

# Manual fallback: if the index page can't be read, list snapshot dates here (YYYY-MM-DD).
EXTRA_SNAPSHOTS: list[str] = ["2025-12-28", "2026-03-30", "2026-06-29"]
