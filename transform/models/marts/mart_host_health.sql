-- Host Health Score (latest snapshot): which hosts should a partner team help first?
-- Score 0-100 =
--   40% guest rating      (average review score / 5)
--   30% responsiveness    (host response rate)
--   30% recent activity   (share of the host's listings with a review in the last 12 months)
-- Hosts with no reviews at all are labelled "New" instead of being scored as failing.

with latest as (
    select * from {{ ref('stg_listings') }}
    where snapshot_date = (select max(snapshot_date) from {{ ref('stg_listings') }})
),

hosts as (
    select
        host_id,
        any_value(host_name)                                         as host_name,
        count(*)                                                     as listings,
        bool_or(is_superhost)                                        as is_superhost,
        avg(review_score)                                            as avg_review_score,
        avg(host_response_rate)                                      as response_rate,
        avg(case when reviews_last_12m > 0 then 1.0 else 0.0 end)    as share_active_listings,
        sum(coalesce(number_of_reviews, 0))                          as total_reviews,
        mode(district)                                               as main_district
    from latest
    group by host_id
),

scored as (
    select
        *,
        round(100 * (
              0.4 * coalesce(avg_review_score / 5, 0)
            + 0.3 * coalesce(response_rate, 0)
            + 0.3 * share_active_listings
        ), 1) as health_score
    from hosts
)

select
    *,
    case
        when total_reviews = 0   then 'New'
        when health_score >= 75  then 'Healthy'
        when health_score >= 50  then 'Watch'
        else 'Needs attention'
    end as health_tier
from scored
order by health_score
