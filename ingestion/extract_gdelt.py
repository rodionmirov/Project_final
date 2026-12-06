#!/usr/bin/env python3
"""Загрузка статей GDELT DOC 2.0 в raw.gdelt_articles."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import date

import clickhouse_connect
import requests
import yaml
from dotenv import load_dotenv

GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
TABLE = "raw.gdelt_articles"
COLUMNS = ["_batch_date", "_topic", "_query", "_payload"]


def fetch_articles(session: requests.Session, query: str, timespan: str,
                   max_records: int) -> list[dict]:
    """Возвращает список статей по одной теме. Пустой список, если ничего не пришло."""
    params = {
        "query": query,
        "mode": "artlist",
        "format": "json",
        "maxrecords": max_records,
        "timespan": timespan,
        "sort": "datedesc",
    }
    resp = session.get(GDELT_URL, params=params, timeout=60)
    resp.raise_for_status()

    body = resp.text.strip()
    if not body:
        # GDELT отдаёт пустое тело при лимите или некорректном запросе
        print(f"  пустой ответ, запрос: {query}", file=sys.stderr)
        return []

    try:
        payload = resp.json()
    except ValueError:
        print(f"  ответ не JSON, первые 200 символов: {body[:200]}", file=sys.stderr)
        return []

    return payload.get("articles", []) or []


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--config", default="config/topics.yml")
    args = parser.parse_args()

    load_dotenv()
    with open(args.config, encoding="utf-8") as f:
        topics = yaml.safe_load(f)["topics"]

    pause = float(os.getenv("GDELT_PAUSE_SECONDS", "6"))
    timespan = os.getenv("GDELT_TIMESPAN", "1d")
    max_records = int(os.getenv("GDELT_MAX_RECORDS", "250"))

    client = clickhouse_connect.get_client(
        host="localhost",
        port=int(os.getenv("CLICKHOUSE_PORT_HTTP", "8123")),
        username=os.getenv("CLICKHOUSE_USER", "news"),
        password=os.getenv("CLICKHOUSE_PASSWORD", ""),
        database=os.getenv("CLICKHOUSE_DB", "news_pulse"),
    )

    session = requests.Session()
    total = 0

    for i, topic in enumerate(topics):
        name, query = topic["name"], topic["query"]
        print(f"[{name}] запрос: {query}")
        articles = fetch_articles(session, query, timespan, max_records)
        print(f"[{name}] получено статей: {len(articles)}")

        if articles:
            rows = [
                (args.batch_date, name, query, json.dumps(a, ensure_ascii=False))
                for a in articles
            ]
            client.insert(TABLE, rows, column_names=COLUMNS)
            total += len(rows)

        if i < len(topics) - 1:
            time.sleep(pause)

    print(f"всего вставлено строк: {total}")
    client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())