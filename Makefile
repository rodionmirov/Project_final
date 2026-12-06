.DEFAULT_GOAL := help
PY := .venv/bin/python
DBT := .venv/bin/dbt

.PHONY: help up down ingest transform pipeline dashboard test clean

help:  ## Список команд
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

up:  ## Поднять ClickHouse
	docker compose up -d

down:  ## Остановить сервисы
	docker compose down

ingest:  ## Собрать данные из HN и GDELT
	$(PY) ingestion/extract_hn.py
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