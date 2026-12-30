-- Slowly Changing Dimension (Type 2) built from periodic snapshots.
-- A new row starts only when a tracked attribute changes, so the table answers
-- "what was this listing's price and type between date A and date B?"

with tracked as (
    select
        listing_id,
        snapshot_date,
        price_thb,
        room_type,
        host_id,
        md5(concat_ws('|', coalesce(cast(price_thb as varchar), ''), room_type, host_id)) as attr_hash
    from {{ ref('stg_listings') }}
),

marked as (
    select
        *,
        lag(attr_hash) over (partition by listing_id order by snapshot_date) as prev_hash
    from tracked
),

changes as (
    -- keep the first row of each listing and every row where something changed
    select * from marked
    where prev_hash is null or attr_hash <> prev_hash
),

latest as (
    select max(snapshot_date) as latest_snapshot from {{ ref('stg_listings') }}
),

last_seen as (
    select listing_id, max(snapshot_date) as last_seen_date
    from {{ ref('stg_listings') }}
    group by listing_id
)

select
    c.listing_id,
    c.price_thb,
    c.room_type,
    c.host_id,
    c.snapshot_date                                                   as valid_from,
    lead(c.snapshot_date) over (partition by c.listing_id order by c.snapshot_date) as valid_to,
    lead(c.snapshot_date) over (partition by c.listing_id order by c.snapshot_date) is null
        and s.last_seen_date = latest.latest_snapshot                 as is_current
from changes c
join last_seen s using (listing_id)
cross join latest
