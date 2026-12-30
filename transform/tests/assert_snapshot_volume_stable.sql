-- Data quality alarm: flag any snapshot whose listing count moved more than 30%
-- from the previous one. Real markets rarely move that fast in one quarter,
-- so a big jump usually means the source data is incomplete.
-- Set to "warn" so the build still finishes, but the problem is reported.
{{ config(severity = 'warn') }}

select snapshot_date, prev_listings, listings, pct_change_listings
from {{ ref('mart_snapshot_summary') }}
where abs(pct_change_listings) > 0.30
