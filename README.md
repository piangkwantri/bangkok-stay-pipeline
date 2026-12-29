# Bangkok Short-Stay Data Pipeline

An automated data pipeline that collects every published snapshot of Bangkok short-stay listings, keeps the history of how prices and supply change over time, and turns it into a host health score and dashboard.

> 🚧 Work in progress. Step 1 (ingestion) is done.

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
warehouse.duckdb  ──►  dbt (coming next)  ──►  dashboard (coming next)
```

## Design choices

- **Incremental:** a snapshot that is already in the landing zone is never downloaded again.
- **Idempotent:** running the pipeline twice gives the same result; files are written to a temporary name and renamed only when complete.
- **Schema-tolerant:** raw columns are stored as text and combined by name, so a new or renamed column in a later snapshot does not break loading. Types are set later in dbt.
- **Auditable:** `ingestion_log` records the row count of every table in every snapshot.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/pipeline.py
```

## Data source

Data from [Inside Airbnb](https://insideairbnb.com/get-the-data/), used for a non-commercial student portfolio project.
