-- One row per snapshot: how big is the market, and how much did it change?
-- This is the table to check first when numbers look wrong.

with listings as (
    select
        snapshot_date,
        count(*)                                                as listings,
        count(distinct host_id)                                 as hosts,
        count(distinct district)                                as districts_covered,
        median(price_thb)                                       as median_price_thb,
        avg(case when price_thb is null then 1 else 0 end)      as share_missing_price,
        avg(case when room_type = 'Entire home/apt' then 1 else 0 end) as share_entire_home
    from {{ ref('stg_listings') }}
    group by snapshot_date
),

movement as (
    select
        snapshot_date,
        count(*) filter (where presence_status = 'new')       as new_listings,
        count(*) filter (where presence_status = 'removed')   as removed_listings,
        count(*) filter (where presence_status = 'returned')  as returned_listings
    from {{ ref('int_listing_presence') }}
    group by snapshot_date
)

select
    l.*,
    m.new_listings,
    m.removed_listings,
    m.returned_listings,
    lag(l.listings) over (order by l.snapshot_date)            as prev_listings,
    round(l.listings / lag(l.listings) over (order by l.snapshot_date) - 1, 3) as pct_change_listings
from listings l
join movement m using (snapshot_date)
order by l.snapshot_date
