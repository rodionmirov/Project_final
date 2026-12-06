# News Pulse

Пайплайн сбора и анализа новостей по темам AI, EV и Climate: от внешних API
до аналитической витрины и дашборда.

## Архитектура

```mermaid
flowchart LR
    A[HN Algolia API] --> C[raw.hn_items]
    B[GDELT API] --> D[raw.gdelt_articles]
    C --> E[dbt staging]
    D --> E
    E --> F[dbt core]
    F --> G[mart_daily_topic_trend]
    G --> H[Streamlit]
```

## Стек

Python 3.14, requests, python-dotenv, clickhouse-connect, ClickHouse 24.8,
dbt-clickhouse, Streamlit.

## Запуск с нуля

```bash
cp .env.example .env
docker compose up -d
pip install -r requirements.txt
make pipeline
make dashboard
```

Дашборд: http://localhost:8501

## Структура

```
ingestion/   скрипты сбора: HN и GDELT
dbt/         модели staging, core, mart
dashboard/   Streamlit-приложение
docker/      init-скрипты ClickHouse
docs/        скриншоты
```

## Модели

| Слой | Модель | Описание |
|---|---|---|
| staging | stg_hn_items | Посты HN с разобранной датой публикации |
| staging | stg_gdelt_articles | Статьи GDELT с разобранной датой публикации |
| core | dim_topic | Справочник тем |
| core | fct_article | Дедуплицированный факт статей по source и url |
| mart | mart_daily_topic_trend | Динамика публикаций по дням и темам |

## Ограничения

GDELT API периодически отвечает 429, поэтому текущая витрина построена на данных HN.
Когда доступ вернётся, достаточно выполнить `make pipeline`, и GDELT попадёт
в витрину без правок кода.

## Результат

![Дашборд](docs/screenshots/dashboard.png)