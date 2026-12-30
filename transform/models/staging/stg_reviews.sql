-- Every snapshot republishes all earlier reviews, so the same review appears
-- up to 4 times. Keep each review once, tagged with the first snapshot it appeared in.

with source as (
    select * from {{ source('raw', 'reviews') }}
)

select
    id                                   as review_id,
    listing_id,
    try_cast("date" as date)             as review_date,
    reviewer_id,
    min(cast(snapshot_date as date))     as first_seen_snapshot
from source
group by all
