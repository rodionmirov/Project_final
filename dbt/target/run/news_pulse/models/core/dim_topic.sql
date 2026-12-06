
  
    
    
    
        


        
  

  insert into `core`.`dim_topic__dbt_backup`
        ("topic_key", "topic_name")

with topics as (

    select distinct topic from `staging`.`stg_hn_items`
    union distinct
    select distinct topic from `staging`.`stg_gdelt_articles`

)

select
    cityHash64(topic) as topic_key,
    topic             as topic_name
from topics
where topic != ''
  