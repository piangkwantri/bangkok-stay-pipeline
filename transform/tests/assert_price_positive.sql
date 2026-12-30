-- A listed price must be above zero (missing prices are allowed and tracked separately).
select listing_snapshot_key, price_thb
from {{ ref('stg_listings') }}
where price_thb <= 0
