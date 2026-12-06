#!/usr/bin/env python3
"""Сбор новостей из открытых RSS-лент: Ars Technica, The Verge, HN Frontpage.

Ленты отдают заголовок, ссылку и дату без ключей и лимитов, поэтому источник
работает как замена GDELT, пока его API отвечает 429. Схема вставки повторяет
raw.gdelt_articles: нормализация делается в dbt staging, здесь только JSON.
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import date, datetime, timezone

import feedparser
import requests
from dotenv import load_dotenv

load_dotenv()

TABLE = "raw.rss_items"
HEADERS = {"User-Agent": "news-pulse/1.0 (educational project)"}

FEEDS = {
    "arstechnica": "https://feeds.arstechnica.com/arstechnica/index",
    "theverge": "https://www.theverge.com/rss/index.xml",
    "hnfrontpage": "https://hnrss.org/frontpage",
}

TOPIC_KEYWORDS = {
    "ai": [
        "artificial intelligence", "machine learning", "openai", "anthropic",
        "deepmind", "neural network", "llm", "chatgpt", "gpt-", "gemini",
        "copilot", "chatbot", "ai model", "ai ",
    ],
    "ev": [
        "electric vehicle", "electric car", "ev ", "tesla", "rivian", "lucid",
        "battery", "charging station", "plug-in", "hybrid", "supercharger",
    ],
    "climate": [
        "climate", "global warming", "emission", "carbon", "renewable",
        "solar", "wind power", "fossil", "greenhouse", "decarbon",
    ],
}


def get_client():
    """Клиент ClickHouse по HTTP, конфиг из .env."""
    import clickhouse_connect

    return clickhouse_connect.get_client(
        host=os.getenv("CLICKHOUSE_HOST", "localhost"),
        port=int(os.getenv("CLICKHOUSE_PORT_HTTP", "8123")),
        username=os.getenv("CLICKHOUSE_USER", "news"),
        password=os.getenv("CLICKHOUSE_PASSWORD", ""),
    )


def detect_topics(text: str) -> list[str]:
    """Темы, на которые похож материал. Одна статья может попасть в несколько."""
    low = text.lower()
    return [topic for topic, words in TOPIC_KEYWORDS.items() if any(w in low for w in words)]


def parse_published(entry) -> date:
    """Дата публикации из RSS или Atom, иначе сегодняшняя."""
    for attr in ("published_parsed", "updated_parsed"):
        struct = entry.get(attr)
        if struct:
            return datetime(*struct[:6], tzinfo=timezone.utc).date()
    return datetime.now(timezone.utc).date()


def fetch_feed(name: str, url: str) -> list[dict]:
    """Забрать одну ленту. Ошибка сети не роняет весь запуск."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"[{name}] пропуск: {exc}")
        return []

    parsed = feedparser.parse(resp.content)
    items: list[dict] = []
    for entry in parsed.entries:
        link = (entry.get("link") or "").strip()
        title = (entry.get("title") or "").strip()
        if not link or not title:
            continue
        items.append(
            {
                "source": name,
                "url": link,
                "title": title,
                "summary": (entry.get("summary") or "")[:2000],
                "published_at": parse_published(entry).isoformat(),
            }
        )
    print(f"[{name}] получено: {len(items)}")
    return items


def main() -> int:
    batch_date = date.today()
    rows: list[tuple] = []
    seen: set[tuple[str, str]] = set()

    for name, url in FEEDS.items():
        for item in fetch_feed(name, url):
            text = f"{item['title']} {item['summary']}"
            for topic in detect_topics(text):
                key = (topic, item["url"])
                if key in seen:
                    continue
                seen.add(key)
                rows.append(
                    (
                        batch_date,
                        topic,
                        item["source"],
                        json.dumps(item, ensure_ascii=False),
                    )
                )
        time.sleep(1)

    if not rows:
        print("нечего вставлять: ни одна лента не дала материалов")
        return 0

    client = get_client()
    client.insert(
        TABLE,
        rows,
        column_names=["_batch_date", "_topic", "_source", "_payload"],
    )
    print(f"всего вставлено строк: {len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())