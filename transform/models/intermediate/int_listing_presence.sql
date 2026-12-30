-- Did each listing exist in each snapshot? Builds a full grid of
-- (listing x every snapshot since it first appeared), then labels each cell:
--   new        first time we see the listing
--   active     present now and in the previous snapshot
--   returned   present now, missing last time, seen before that
--   removed    missing now, present last time
--   absent     missing now and last time

with snapshots as (
    select distinct snapshot_date from {{ ref('stg_listings') }}
),

first_seen as (
    select listing_id, min(snapshot_date) as first_seen_date
    from {{ ref('stg_listings') }}
    group by listing_id
),

grid as (
    select f.listing_id, s.snapshot_date, f.first_seen_date
    from first_seen f
    join snapshots s on s.snapshot_date >= f.first_seen_date
),

flags as (
    select
        g.listing_id,
        g.snapshot_date,
        g.first_seen_date,
        l.listing_id is not null as is_present
    from grid g
    left join {{ ref('stg_listings') }} l
        on l.listing_id = g.listing_id and l.snapshot_date = g.snapshot_date
),

with_previous as (
    select
        *,
        lag(is_present) over (partition by listing_id order by snapshot_date) as was_present
    from flags
)

select
    listing_id,
    snapshot_date,
    is_present,
    case
        when snapshot_date = first_seen_date      then 'new'
        when is_present and was_present           then 'active'
        when is_present and not was_present       then 'returned'
        when not is_present and was_present       then 'removed'
        else 'absent'
    end as presence_status
from with_previous
