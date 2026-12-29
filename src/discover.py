"""Step 1 of the pipeline: find which Bangkok snapshots exist.

Inside Airbnb publishes a new snapshot roughly every quarter. Each snapshot has
its own folder named by date, e.g.
    https://data.insideairbnb.com/thailand/central-thailand/bangkok/2026-09-22/data/listings.csv.gz
We read the "Get the data" page and pull out every Bangkok date it links to.
"""

import re

import requests

from config import CITY_PATH, EXTRA_SNAPSHOTS, INDEX_URL

HEADERS = {"User-Agent": "bangkok-stay-pipeline (student portfolio project)"}
DATE_PATTERN = re.compile(re.escape(CITY_PATH) + r"/(\d{4}-\d{2}-\d{2})/")


def find_snapshot_dates(html: str) -> list[str]:
    """Return the unique snapshot dates found in the page, oldest first."""
    return sorted(set(DATE_PATTERN.findall(html)))


def discover_snapshots() -> list[str]:
    response = requests.get(INDEX_URL, headers=HEADERS, timeout=60)
    response.raise_for_status()
    dates = set(find_snapshot_dates(response.text)) | set(EXTRA_SNAPSHOTS)
    if not dates:
        raise RuntimeError(
            "No Bangkok snapshots found on the index page. "
            "The page layout may have changed; add dates to EXTRA_SNAPSHOTS in config.py."
        )
    return sorted(dates)


if __name__ == "__main__":
    for d in discover_snapshots():
        print(d)
