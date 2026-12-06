.DEFAULT_GOAL := help
PY := .venv/bin/python
DBT := .venv/bin/dbt

.PHONY: help up init-db down ingest transform pipeline dashboard test clean

help:  ## Список команд
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

up:  ## Поднять ClickHouse
	docker compose up -d

init-db:  ## Создать raw-таблицы на существующем volume
	for f in docker/init/*.sql; do docker compose exec -T clickhouse clickhouse-client --user news --password news_local --multiquery < $$f; done

down:  ## Остановить сервисы
	docker compose down

ingest:  ## Собрать данные из HN, RSS и GDELT
	$(PY) ingestion/extract_hn.py
	$(PY) ingestion/extract_rss.py
	-$(PY) ingestion/extract_gdelt.py

transform:  ## Пересобрать модели dbt
	cd dbt && ../$(DBT) run --profiles-dir .

pipeline: ingest transform  ## Полный пересчёт: сбор данных и dbt
	@echo "Готово. Витрина mart обновлена."

dashboard:  ## Запустить дашборд
	$(PY) -m streamlit run dashboard/app.py

test:  ## Проверить соединение и конфиг dbt
	cd dbt && ../$(DBT) debug --profiles-dir .

clean:  ## Удалить артефакты dbt
	rm -rf dbt/target dbt/logs