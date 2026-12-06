

  create or replace view `staging`.`stg_hn_items` 
  
    
  
  
    
    
  as (
    with extracted as (

    select
        JSONExtractString(_payload, 'objectID')      as object_id,
        JSONExtractString(_payload, 'title')         as title,
        JSONExtractString(_payload, 'url')           as url,
        JSONExtractString(_payload, 'author')        as author,
        JSONExtractInt(_payload, 'points')           as points,
        JSONExtractInt(_payload, 'num_comments')     as num_comments,
        JSONExtractString(_payload, 'created_at')    as created_at,
        _topic                                       as topic,
        _batch_date                                  as batch_date,
        _ingested_at                                 as ingested_at
    from `raw`.`hn_items`

)

select
    object_id,
    title,
    url,
    author,
    points,
    num_comments,
    topic,
    batch_date,
    ingested_at,
    parseDateTimeBestEffortOrNull(created_at) as published_at
from extracted
where published_at is not null
  and object_id != ''
    
  )
      
      
                    -- end_of_sql
                    
                    