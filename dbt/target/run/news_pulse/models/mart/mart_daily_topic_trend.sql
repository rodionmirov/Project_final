
  
    
    
    
        


        
  

  insert into `mart`.`mart_daily_topic_trend__dbt_backup`
        ("published_date", "topic", "articles", "unique_urls", "avg_points", "total_comments")

select
    published_date,
    topic,
    count()                  as articles,
    uniqExact(url)           as unique_urls,
    avg(points)              as avg_points,
    sum(comments)            as total_comments
from `core`.`fct_article`
group by published_date, topic
order by published_date, topic
  