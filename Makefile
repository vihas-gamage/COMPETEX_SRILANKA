.PHONY: dev dev-native test test-api test-web eval seed migrate lint build-web generate-client

dev:
	docker compose -f infra/docker-compose.yml up --build

migrate:
	cd apps/api && alembic upgrade head

seed:
	cd apps/api && python -m app.db.seed

test: test-api eval test-web

test-api:
	cd apps/api && pytest -v --cov=app --cov-report=term-missing

eval:
	python -m evals.runner

test-web:
	cd apps/web && npm run test

lint:
	cd apps/api && ruff check app ../../workers ../../evals
	cd apps/web && npm run lint && npm run typecheck

build-web:
	cd apps/web && npm run build

generate-client:
	python apps/api/scripts/export_openapi.py
	node packages/api-client/scripts/generate.mjs
