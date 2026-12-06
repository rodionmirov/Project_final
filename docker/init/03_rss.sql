CREATE TABLE IF NOT EXISTS raw.rss_items
(
    `_ingested_at` DateTime DEFAULT now(),
    `_batch_date` Date,
    `_topic` LowCardinality(String),
    `_source` LowCardinality(String),
    `_payload` String
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(_batch_date)
ORDER BY (_batch_date, _topic, _source);