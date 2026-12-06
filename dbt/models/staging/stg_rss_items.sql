{{ config(materialized='view') }}

with extracted as (

    select
        JSONExtractString(_payload, 'title')         as title,
        JSONExtractString(_payload, 'url')           as url,
        JSONExtractString(_payload, 'source')        as feed,
        JSONExtractString(_payload, 'summary')       as summary,
        JSONExtractString(_payload, 'published_at')  as published_at_raw,
        _topic                                       as topic,
        _batch_date                                  as batch_date,
        _ingested_at                                 as ingested_at
    from {{ source('raw', 'rss_items') }}

)

select
    title,
    url,
    feed,
    summary,
    topic,
    batch_date,
    ingested_at,
    parseDateTimeBestEffortOrNull(published_at_raw) as published_at
from extracted
where url != ''
  and published_at is not null