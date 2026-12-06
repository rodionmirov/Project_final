{{ config(materialized='view') }}

select
    JSONExtractString(_payload, 'title')                        as title,
    JSONExtractString(_payload, 'url')                          as url,
    JSONExtractString(_payload, 'source')                       as source,
    JSONExtractString(_payload, 'summary')                      as summary,
    _topic                                                      as topic,
    toDateOrNull(JSONExtractString(_payload, 'published_at'))   as published_date
from raw.rss_items
where JSONExtractString(_payload, 'url') != ''