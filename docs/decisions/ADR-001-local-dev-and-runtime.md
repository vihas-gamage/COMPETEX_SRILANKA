# ADR-001: Dual-Mode Local Development Runtime (Docker Compose + Native Windows)

- **Date:** 2026-12-11
- **Status:** Accepted

## Context
COMPETEX targets PostgreSQL (with `pg_trgm` and `pgvector`), Redis, Celery/Arq workers, Mailpit, FastAPI, and Next.js in production and via `infra/docker-compose.yml`. However, the build host runs Windows with Node `v24.13.1`, npm, and Python `3.10.6`, without Docker, `pnpm`, or `uv` installed.

## Decision
1. Ship a full, production-aligned `infra/docker-compose.yml` (`web`, `api`, `worker`, `scheduler`, `postgres` with `pgvector/pgvector:pg16`, `redis`, `mailpit`) runnable with one command (`make dev` or `docker compose -f infra/docker-compose.yml up --build`).
2. Keep the backend 100% SQLAlchemy 2 async dialect-aware so it runs identically on:
   - **PostgreSQL (`postgresql+asyncpg`)** with `pg_trgm`, `pgvector`, GIN `tsvector`, and SQL view `v_competitions_with_status` in Docker / CI / production.
   - **SQLite (`sqlite+aiosqlite`)** with FTS/normalized search fallback and matching SQL view `v_competitions_with_status` for zero-Docker local execution and fast Pytest suites.
3. Use `npm` for `apps/web` and `packages/api-client`, and standard Python `venv` + `pip` for `apps/api` and `workers`.
4. Include an in-process SMTP test harness + Mailpit adapter so end-to-end reminder email verification runs reliably both against Mailpit (Docker) and locally without Docker.

## Consequences
- Every milestone is genuinely executed, built, and verified locally on the host with zero skipped tests.
- Production deployments still get full PostgreSQL full-text search, trigram similarity, and `pgvector` embeddings via Alembic migrations.
