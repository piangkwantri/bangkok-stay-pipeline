-- One row per listing per snapshot, with proper types.
-- try_cast returns NULL instead of failing when a value is malformed,
-- so one bad row can never stop the whole pipeline.

with source as (
    select * from {{ source('raw', 'listings') }}
)

select
    id || '_' || cast(snapshot_date as varchar)            as listing_snapshot_key,
    id                                                       as listing_id,
    cast(snapshot_date as date)                              as snapshot_date,
    name                                                     as listing_name,

    -- host
    host_id,
    host_name,
    try_cast(host_since as date)                             as host_since,
    host_is_superhost = 't'                                  as is_superhost,
    try_cast(replace(host_response_rate, '%', '') as double) / 100   as host_response_rate,
    try_cast(calculated_host_listings_count as integer)      as host_listings_count,

    -- location
    neighbourhood_cleansed                                   as district,
    try_cast(latitude as double)                             as latitude,
    try_cast(longitude as double)                            as longitude,

    -- the property
    room_type,
    property_type,
    try_cast(accommodates as integer)                        as accommodates,
    try_cast(bedrooms as integer)                            as bedrooms,

    -- price: published as text like "$1,350.00"; for Bangkok the amount is in THB
    try_cast(replace(replace(price, '$', ''), ',', '') as double)    as price_thb,
    try_cast(minimum_nights as integer)                      as minimum_nights,
    try_cast(availability_365 as integer)                    as availability_365,
    instant_bookable = 't'                                   as is_instant_bookable,

    -- reviews
    try_cast(number_of_reviews as integer)                   as number_of_reviews,
    try_cast(number_of_reviews_ltm as integer)               as reviews_last_12m,
    try_cast(review_scores_rating as double)                 as review_score,
    try_cast(first_review as date)                           as first_review_date,
    try_cast(last_review as date)                            as last_review_date

from source
