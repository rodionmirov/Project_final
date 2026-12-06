#!/usr/bin/env python3
"""Загрузка историй Hacker News (Algolia API) в raw.hn_items."""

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

HN_URL = "https://hn.algolia.com/api/v1/search_by_date"
TABLE = "raw.hn_items"
COLUMNS = ["_batch_date", "_topic", "_query", "_payload"]


def fetch_page(session: requests.Session, query: str, page: int,
               per_page: int, retries: int = 3, backoff: int = 5) -> list[dict]:
    """Одна страница результатов. Пустой список при неудаче."""
    params = {
        "query": query,
        "tags": "story",
        "hitsPerPage": per_page,
        "page": page,
    }
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(HN_URL, params=params, timeout=60)
            resp.raise_for_status()
            return resp.json().get("hits", []) or []
        except (requests.exceptions.RequestException, ValueError) as e:
            print(f"  страница {page}, попытка {attempt}/{retries}: {e}",
                  file=sys.stderr)
            if attempt == retries:
                return []
            time.sleep(backoff * attempt)
    return []


def fetch_hits(session: requests.Session, query: str, per_page: int,
               max_pages: int) -> list[dict]:
    """Собирает страницы, пока они не кончатся или не упрёмся в max_pages."""
    hits: list[dict] = []
    for page in range(max_pages):
        batch = fetch_page(session, query, page, per_page)
        if not batch:
            break
        hits.extend(batch)
        print(f"  страница {page}: +{len(batch)}")
        if len(batch) < per_page:
            break
        time.sleep(1)
    return hits


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--config", default="config/topics.yml")
    args = parser.parse_args()

    load_dotenv()
    with open(args.config, encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}
    topics = config.get("topics") or []
    if not topics:
        print(f"в {args.config} нет списка topics", file=sys.stderr)
        return 1

    per_page = int(os.getenv("HN_HITS_PER_PAGE", "100"))
    max_pages = int(os.getenv("HN_MAX_PAGES", "3"))

    client = clickhouse_connect.get_client(
        host="localhost",
        port=int(os.getenv("CLICKHOUSE_PORT_HTTP", "8123")),
        username=os.getenv("CLICKHOUSE_USER", "news"),
        password=os.getenv("CLICKHOUSE_PASSWORD", ""),
        database=os.getenv("CLICKHOUSE_DB", "news_pulse"),
    )

    session = requests.Session()
    total = 0

    for topic in topics:
        name = topic["name"]
        query = topic.get("hn_query") or name
        print(f"[{name}] запрос: {query}")
        hits = fetch_hits(session, query, per_page, max_pages)
        print(f"[{name}] получено: {len(hits)}")

        if hits:
            rows = [
                (args.batch_date, name, query, json.dumps(h, ensure_ascii=False))
                for h in hits
            ]
            client.insert(TABLE, rows, column_names=COLUMNS)
            total += len(rows)

    print(f"всего вставлено строк: {total}")
    client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())