# COMPETEX Sri Lanka

> **Discover. Compete. Achieve.**
> Sri Lanka's centralised competition discovery & intelligence platform — one trusted destination for school students, undergraduates, graduates, professionals, and entrepreneurs to discover verified competitions with accurate **Asia/Colombo (UTC+05:30)** deadlines and field-level source provenance.

---

## Key Capabilities

### 1. Real Research-Backed Data (Zero Fabrication)
- **70 Sri Lankan sources** investigated via live HTTP + `robots.txt` probing (`research/source-directory.csv`): **61 verified**, **9 honestly marked inaccessible** with exact error codes, **28 RSS/Atom feeds**, and **15 XML sitemaps** detected.
- **22 real Sri Lankan competitions** seeded directly from live research (`research/competition-evidence.md`), including currently open late-2026 / early-2027 opportunities (COSL 2027, IEEE IES GenAI Colombo Finals, SLAIO 2027, SLIIT Inter-School AI Grand Challenge, Sahasak Nimavum 2027, YAI Singapore SL Track, ICBM 2027 HDR Pitching, NSF Tech D Grant) and completed 2026 landmarks (SLRC 2026, SLIIT CodeFest 2026, SLIIT Robofest 2026, MoraXtreme 10.0, ReidXtreme 5.0, InnovateX 1.0, 45th National Youth Awards).
- Unknown dates and TBA prizes are stored as `null` / `unknown` and rendered honestly as **"Not announced"** / **"Prizes TBA"**.

### 2. Intelligent Competition Discovery Engine (`workers/` + `evals/`)
- **Respectful SSRF-Hardened Fetcher:** `CompetexBot/1.0`, cached `robots.txt`, per-host throttling, conditional `ETag`/`If-Modified-Since`, and strict SSRF IP blocking across initial URLs and every redirect hop.
- **AI Extraction with Literal Evidence Validation:** Provider-agnostic layer (Anthropic Claude + deterministic trilingual English/Sinhala/Tamil fallback). Any extracted field whose `evidence_text` does not literally appear in the source snapshot is deterministically dropped to `null`.
- **Golden Set Evaluation (`evals/`):** 32 benchmark cases (15 real + 17 synthetic including Sinhala, Tamil, non-competitions, tenders/vacancies, and non-SL events). CI fails if Macro F1 regresses below threshold (current score: **1.000 Macro F1**).
- **Multi-Signal Deduplication:** Normalized title + organiser + character trigrams + token cosine + canonical registration URL. Reversible merge/split retaining all supporting source URLs.
- **Asia/Colombo Deadline Engine:** Shared Python (`status_engine.py`) + SQL view (`v_competitions_with_status`). Date-only deadlines close at `23:59:59+05:30` without fabricating clock times; expired registrations never appear in Open, Closing Soon, Featured, Recommendations, or Reminders.

### 3. Editorial Precision UI (`apps/web`)
- **Next.js App Router (SSR)** with dynamic `generateMetadata()` Open Graph tags for rich WhatsApp, Facebook, and LinkedIn link previews.
- **OKLCH Design Tokens** (`apps/web/src/styles/tokens.css`): dark-first near-black navy + warm off-white light theme, WCAG AA contrast, Lucide icons, deterministic category SVG art & organiser monograms (never random stock images).
- **Signature Components:** `⌘K` Command Palette, Deadline Ring urgency scale, Verification Badges with tooltips, 3 Competition Card variants + Compact Row, Desktop Filter Rail + Mobile Bottom Filter Sheet, **4 Discovery Views** (Grid, List, Calendar, and interactive **25-District Sri Lanka SVG Map**), interactive **"Am I eligible?"** checker, `.ics` + Google Calendar export, WhatsApp Share, and `/design-system` component gallery.
- **Trilingual UI Architecture:** English, Sinhala (`සිං`), and Tamil (`தமி`) switcher with live key-coverage report.

### 4. Accounts, Organiser Portal & Admin Console
- **Auth & Security:** Argon2 password hashing, `httpOnly` signed session cookies, double-submit CSRF protection, RBAC (`user`, `organiser`, `reviewer`, `admin`), PDPA No. 9 of 2022 right-to-erasure.
- **My Opportunities Dashboard:** Saved competitions, applied tracking, explainable personalised recommendations, in-app notifications, 7-day / 1-day SMTP email reminders with one-click unsubscribe & Colombo quiet hours.
- **Community Poster & Link Submissions:** First-class social poster upload (Pillow image validation + size limits) -> extraction -> Human Review Queue.
- **Organiser Portal:** Organisation creation (unverified by default), official verification request workflow, competition submission & document uploads.
- **Admin Console:** Live-DB Recharts analytics, side-by-side AI Evidence Review Queue, 70-source Health Registry with 1-click collector runs, Dedupe merge/split, Organisation verification, Eval F1 scoreboard, and Audit Logs.

---

## Technology Stack & Pinned Versions

| Layer | Technology & Verified Version |
|---|---|
| Frontend | Next.js `15.5.7` (App Router), React `19.0.0`, TypeScript `5.7.3` (strict), Tailwind CSS `3.4.17`, TanStack Query `5.66`, Recharts `2.15`, Lucide React, Vitest `3.2` |
| API Client | Auto-generated TypeScript interfaces from FastAPI OpenAPI (`packages/api-client/`) |
| Backend | Python `3.10+`, FastAPI `0.162.5`, Pydantic `2.14.4`, SQLAlchemy `2.0.59` (async), Alembic `1.20.1`, Argon2 (`argon2-cffi`), `httpx`, `BeautifulSoup4`, `Pillow`, Pytest `8.4.2`, Ruff `0.17` |
| Database | PostgreSQL 16 (`pgvector/pgvector:pg16` with `pg_trgm`, `pgvector`, GIN `tsvector`) in Docker/Production; `aiosqlite` local fallback |
| Infrastructure | Docker Compose (`web`, `api`, `worker`, `scheduler`, `postgres`, `redis`, `mailpit`), GitHub Actions CI |

---

## Repository Structure

```text
competex-sri-lanka/
├── apps/
│   ├── web/               # Next.js App Router frontend
│   └── api/               # FastAPI async backend, models, Alembic migrations, Pytest suite
├── workers/               # Discovery collectors, AI extraction, dedupe, monitoring, search adapters
├── packages/
│   └── api-client/        # OpenAPI JSON + auto-generated TypeScript types
├── evals/                 # 32-case extraction golden set, runner & latest report
├── research/              # 70-source CSV, verification summary, 22 real competitions evidence, findings
├── docs/                  # architecture.md, database.md, api.md, decisions/ (ADRs)
├── infra/                 # docker-compose.yml, Dockerfile.api, Dockerfile.web
├── .github/workflows/     # CI (lint, migrations, pytest, extraction eval, Next.js production build)
├── DEVLOG.md
├── Makefile
└── .env.example
```

---

## Quick Start

### Option A — One-Command Docker Compose (Recommended when Docker is available)
```bash
cp .env.example .env
make dev
# Frontend: http://localhost:3000
# API & Swagger: http://localhost:8000/docs
# Mailpit Email UI: http://localhost:8025
```

### Option B — Native Local Development (Windows / macOS / Linux without Docker)
```bash
# 1. Backend API (terminal 1)
cd apps/api
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload --port 8000

# 2. Frontend Web (terminal 2)
cd apps/web
npm install
npm run dev
```

Default seeded local administrator credentials (development only — change immediately in production):
- **Email:** `admin@competex.lk`
- **Password:** `CompetexAdmin!2026`

---

## Running Tests, Evals & Collectors

```bash
# Backend Pytest suite (all 9 named trust/deadline/security tests + 2 full E2E flows)
cd apps/api && pytest -v --cov=app/services --cov=app/core

# Extraction Golden-Set Evaluation (32 cases)
python -m evals.runner --fail-under-f1 0.85

# Run live discovery on verified Sri Lankan sources
cd apps/api && PYTHONPATH=../..:. python -m workers.tasks.runner --mode once --limit 6

# Frontend Typecheck, Vitest & Production Build
cd apps/web && npm run typecheck && npm run test && npm run build
```

---

## Deployment Guide

1. **Database & Redis:** Provision managed PostgreSQL 16 (enable `pg_trgm` and `vector` extensions) and managed Redis.
2. **Backend API & Workers (Railway / Render / Fly.io):**
   - Deploy `infra/Dockerfile.api` for the API (`uvicorn app.main:app --host 0.0.0.0 --port 8000`) and a second container for the scheduled discovery worker (`python -m workers.tasks.runner --mode scheduler`).
   - Configure required env vars from `.env.example`: `APP_ENV=production`, `ALLOW_FIXTURES=false`, `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, `CORS_ORIGINS`, `EMAIL_PROVIDER=resend`, `RESEND_API_KEY`, and optionally `ANTHROPIC_API_KEY`.
   - Run `alembic upgrade head` on release.
3. **Frontend (Vercel):**
   - Root directory: `apps/web`.
   - Set `NEXT_PUBLIC_APP_ENV=production`, `NEXT_PUBLIC_API_URL=https://api.your-domain.lk/api/v1`, `NEXT_PUBLIC_SITE_URL=https://your-domain.lk`.
   - Build command runs `node scripts/check-production-guard.mjs && next build`.

---

## Honest Implementation Status

| Status | Features |
|---|---|
| **Implemented & Verified** | 70-source research directory, 22 real competitions with provenance, FastAPI async REST API (62 endpoints), Alembic migrations, SQL status view + Asia/Colombo deadline engine, SSRF-guarded fetcher, AI + multilingual heuristic extractor with literal evidence validator, 32-case eval runner (`1.000` F1), reversible dedupe merge/split, Argon2 auth + CSRF + RBAC, saved items & explainable recommendations, real SMTP reminder delivery, poster/link submissions, organiser portal, admin moderation & Recharts analytics, Next.js App Router UI with SSR OG previews, 4 views (Grid/List/Calendar/25-District Map), `⌘K` Command Palette, OKLCH dark/light themes, EN/SI/TA UI switcher, Vitest + Pytest + Ruff + Next.js production build. |
| **Adapter Built (Disabled Until Keys Configured)** | Anthropic Claude live LLM calls (`ANTHROPIC_API_KEY`), Brave Search discovery (`BRAVE_SEARCH_API_KEY`), Google OAuth (`GOOGLE_CLIENT_ID`/`SECRET`), Resend production email (`RESEND_API_KEY`), Sentry (`SENTRY_DSN`). |
| **Planned (P1/P2)** | Live Playwright visual regression / Lighthouse CI audit in hosted browser environment, native Tesseract/Cloud Vision OCR for text-free poster images without caption hints, Web Push VAPID keys, full PWA service worker offline sync, official approved social-page API integrations. |
