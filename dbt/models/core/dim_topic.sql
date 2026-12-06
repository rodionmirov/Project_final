{{ config(materialized='table') }}

with topics as (

    select distinct topic from {{ ref('stg_hn_items') }}
    union distinct
    select distinct topic from {{ ref('stg_gdelt_articles') }}

)

select
    cityHash64(topic) as topic_key,
    topic             as topic_name
from topics
where topic != ''