

  create or replace view `staging`.`stg_gdelt_articles` 
  
    
  
  
    
    
  as (
    with extracted as (

    select
        JSONExtractString(_payload, 'url')           as url,
        JSONExtractString(_payload, 'title')         as title,
        JSONExtractString(_payload, 'domain')        as domain,
        JSONExtractString(_payload, 'language')      as language,
        JSONExtractString(_payload, 'sourcecountry') as source_country,
        JSONExtractString(_payload, 'seendate')      as seendate,
        _topic                                       as topic,
        _batch_date                                  as batch_date,
        _ingested_at                                 as ingested_at
    from `raw`.`gdelt_articles`

)

select
    url,
    title,
    domain,
    language,
    source_country,
    topic,
    batch_date,
    ingested_at,
    parseDateTimeBestEffortOrNull(
        concat(
            substring(seendate, 1, 4), '-', substring(seendate, 5, 2), '-',
            substring(seendate, 7, 2), ' ',
            substring(seendate, 10, 2), ':', substring(seendate, 12, 2), ':',
            substring(seendate, 14, 2)
        )
    ) as published_at
from extracted
where published_at is not null
  and url != ''
    
  )
      
      
                    -- end_of_sql
                    
                    