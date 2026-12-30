-- One row per district per snapshot: supply, price and quality by area.

with base as (
    select
        district,
        snapshot_date,
        count(*)                                                as listings,
        median(price_thb)                                       as median_price_thb,
        round(avg(review_score), 2)                             as avg_review_score,
        round(avg(case when is_superhost then 1 else 0 end), 3) as share_superhost,
        round(avg(case when room_type = 'Entire home/apt' then 1 else 0 end), 3) as share_entire_home
    from {{ ref('stg_listings') }}
    group by district, snapshot_date
)

select
    *,
    listings - lag(listings) over (partition by district order by snapshot_date)  as change_in_listings
from base
order by district, snapshot_date
