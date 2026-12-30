-- Bangkok's districts. The list is the same in every snapshot, so take the latest.

select distinct neighbourhood as district
from {{ source('raw', 'neighbourhoods') }}
where cast(snapshot_date as date) = (
    select max(cast(snapshot_date as date)) from {{ source('raw', 'neighbourhoods') }}
)
