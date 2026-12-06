
  
    
    
    
        


        
  

  insert into `core`.`fct_article__dbt_backup`
        ("article_key", "topic_key", "source", "topic", "title", "url", "domain", "points", "comments", "published_at", "published_date", "ingested_at")

with unioned as (

    select
        'gdelt'                            as source,
        topic,
        url,
        title,
        nullIf(domain, '')                 as domain,
        published_at,
        toDate(published_at)               as published_date,
        cast(null as Nullable(Int32))      as points,
        cast(null as Nullable(Int32))      as comments,
        ingested_at
    from `staging`.`stg_gdelt_articles`

    union all

    select
        'hn'                               as source,
        topic,
        coalesce(
            nullIf(url, ''),
            concat('https://news.ycombinator.com/item?id=', object_id)
        )                                  as url,
        title,
        domain(
            coalesce(nullIf(url, ''), 'https://news.ycombinator.com')
        )                                  as domain,
        published_at,
        toDate(published_at)               as published_date,
        points,
        num_comments                       as comments,
        ingested_at
    from `staging`.`stg_hn_items`

    union all

    select
        'rss'                              as source,
        topic,
        url,
        title,
        domain(url)                        as domain,
        published_at,
        toDate(published_at)               as published_date,
        cast(null as Nullable(Int32))      as points,
        cast(null as Nullable(Int32))      as comments,
        ingested_at
    from `staging`.`stg_rss_items`

),

ranked as (

    select
        *,
        row_number() over (
            partition by source, url
            order by ingested_at desc
        ) as rn
    from unioned

)

select
    cityHash64(source, url) as article_key,
    cityHash64(topic)       as topic_key,
    source,
    topic,
    title,
    url,
    domain,
    points,
    comments,
    published_at,
    published_date,
    ingested_at
from ranked
where rn = 1
  