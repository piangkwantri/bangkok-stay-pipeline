# Bangkok Short-Stay Data Pipeline

An automated data pipeline that collects every published snapshot of Bangkok short-stay listings, keeps the history of how prices and supply change over time, and turns it into a host health score and dashboard.

**Live dashboard:** https://bangkok-stay.streamlit.app

Runs by itself on the 5th of every month on GitHub Actions: new snapshots are ingested, every model is rebuilt and tested, and the dashboard updates.

## Architecture

```
Inside Airbnb (quarterly snapshots)
        │  discover.py   find every Bangkok snapshot date
        ▼
data/raw/<date>/          downloaded files (deleted after conversion)
        │  extract.py    incremental: only new snapshots are downloaded
        ▼
data/landing/<table>/snapshot_date=<date>/part-0.parquet
        │  load.py       DuckDB views over all snapshots + ingestion log
        ▼
warehouse.duckdb  ──►  dbt: staging → intermediate → marts  ──►  export.py  ──►  Streamlit dashboard
```

## Automation

`.github/workflows/pipeline.yml` runs the whole pipeline once a month (and on demand from the Actions tab) on a fresh GitHub machine:

1. **Restore** the landing zone from the `pipeline-state` Release.
2. **Ingest** any new snapshot, **build** all dbt models and **run** every test. A failing test stops the run, so bad data never reaches the dashboard.
3. **Export** the dashboard data and **save** the landing zone back to the Release.
4. **Commit** the new dashboard files; Streamlit Community Cloud redeploys on its own.

Why a Release: Inside Airbnb keeps only about 12 months of snapshots online, so the pipeline must keep its own copy of every snapshot it has loaded. Storage (the Release asset) is kept apart from compute (the throwaway runner), and the `ingestion_log` is saved with the data, so the audit trail survives each rebuild.

## Design choices

- **Incremental:** a snapshot that is already in the landing zone is never downloaded again.
- **Idempotent:** running the pipeline twice gives the same result; files are written to a temporary name and renamed only when complete.
- **Schema-tolerant:** raw columns are stored as text and combined by name, so a new or renamed column in a later snapshot does not break loading. Types are set later in dbt.
- **Auditable:** `ingestion_log` records the row count of every table in every snapshot.
- **Privacy by design:** host names, reviewer names and review text are dropped when files are converted, because no model needs them. They are never stored, published or shown; hosts appear by Inside Airbnb ID only.

## Data models (dbt)

| Layer | Model | What it holds |
|---|---|---|
| staging | `stg_listings` | Typed listings, one row per listing per snapshot (price text like `$1,350.00` becomes a number) |
| staging | `stg_reviews` | Each review once; every snapshot republishes old reviews, so they are deduplicated |
| intermediate | `int_listing_presence` | For every listing and snapshot: new, active, removed, returned or absent |
| intermediate | `int_listing_history` | Slowly Changing Dimension (Type 2): a new row only when price, room type or host changes |
| marts | `mart_snapshot_summary` | Market size and movement per snapshot |
| marts | `mart_district_snapshot` | Supply, price and quality per district per snapshot |
| marts | `mart_host_health` | Host Health Score 0–100 (40% rating, 30% response rate, 30% recent activity) and tier |

**Tests (20+):** unique and non-null keys, accepted room types, every district must exist in the official district list, prices must be positive, and a volume alarm that warns when a snapshot's listing count moves more than 30% from the previous one.

## Finding: an incomplete source snapshot

The volume alarm flagged the 30 March 2026 snapshot: it holds 16,444 listings, against about 30,000 in the snapshots before and after it.

| Snapshot | Listings | New | Removed | Returned |
|---|---:|---:|---:|---:|
| 2025-12-28 | 29,888 | 29,888 | 0 | 0 |
| 2026-03-30 | 16,444 | 2,277 | 15,721 | 0 |
| 2026-06-29 | 31,069 | 4,954 | 1,046 | 10,717 |
| 2026-09-22 | 30,922 | 2,400 | 2,705 | 158 |

In a normal quarter, 1,000–2,700 listings leave the market. In March, 15,721 disappeared, and 10,717 of them (68%) came back unchanged in the very next snapshot. Real hosts do not close and reopen on that scale, so the March snapshot is most likely an incomplete scrape rather than a real drop in supply.

**Impact:** comparisons that involve March 2026 (listing counts, new and removed listings, price trends) should exclude it or be read with care. The pipeline keeps the data but flags it, so the decision stays visible instead of hidden.

## Dashboard

`dashboard/app.py` is a Streamlit app with four views: listings over time (with the incomplete March snapshot marked), a district map of price, supply and ratings, the Host Health Score table with district and tier filters, and the data quality checks. It reads small Parquet exports in `dashboard/data/`, so it can run on Streamlit Community Cloud without the warehouse.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/pipeline.py        # 1. ingest new snapshots
cd transform
dbt build                     # 2. build all models and run all tests
cd ..
python src/export.py          # 3. export dashboard data
streamlit run dashboard/app.py  # 4. open the dashboard
python src/state.py pack      # optional: archive data/landing for the automated runs
```

## Data source

Data from [Inside Airbnb](https://insideairbnb.com/get-the-data/), used for a non-commercial student portfolio project.
