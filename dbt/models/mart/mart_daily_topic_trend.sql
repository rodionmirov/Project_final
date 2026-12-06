{{ config(materialized='table') }}

select
    published_date,
    topic,
    count()                  as articles,
    uniqExact(url)           as unique_urls,
    avg(points)              as avg_points,
    sum(comments)            as total_comments
from {{ ref('fct_article') }}
group by published_date, topic
order by published_date, topic