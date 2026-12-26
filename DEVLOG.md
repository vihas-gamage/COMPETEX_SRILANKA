# COMPETEX Sri Lanka — Engineering Development Log (DEVLOG)

---

## Milestone 0 — Research & Ecosystem Discovery (2026-12-11)

### Plan & Timebox
- Timeboxed live web discovery + automated `robots.txt` / HTTP verification of 70 Sri Lankan institutional, university, society, government, olympiad, startup, creative, and esports sources.
- Deliverables: `research/source-directory.csv`, `research/source-directory.md`, `research/competition-evidence.md`, `research/data-collection-methods.md`, `research/research-findings.md`.

### Decisions & Findings
- **Environment check:** Windows host with Node `v24.13.1`, npm, Python `3.10.6`, Git `2.53.0`. Docker, pnpm, and uv are not installed locally; therefore `infra/docker-compose.yml` is authored for one-command Docker deployment while native local development & automated verification use Python `venv` + async SQLite/PostgreSQL and Next.js (`npm`). Recorded in `docs/decisions/ADR-001-local-dev-and-runtime.md`.
- **Live source probe:** Probed 70 candidate Sri Lankan URLs using `CompetexBot/1.0 (+https://competex.lk/about)`. **61 verified**, **9 inaccessible** (honestly documented with exact errors: 2 SSL chain failures, 2 dormant seasonal subdomains, 2 HTTP 308 redirects, 1 HTTP 403 WAF block, 1 HTTP 405, 1 HTTP 503). **28 RSS/Atom feeds** and **15 XML sitemaps** were auto-detected.
- **Real competitions:** Collected **22 real Sri Lankan competitions** with exact evidence snippets and URLs (15 currently open/upcoming across Dec 2026 – Apr 2027, plus 7 completed 2026 landmark competitions to verify expired-status exclusion). Zero fabricated fields; unconfirmed dates/prizes stored as `unknown` / `null`.

### Verification Report (M0)
- **Commands executed:**
  - `python scratch/probe_sources.py` (with network access): `total: 70, verified: 61, inaccessible: 9, rss_found: 28, sitemap_found: 15`.
  - Generated `research/source-directory.csv` (70 rows, 12 required columns).
- **Passed:** 70 ≥ 60 candidate sources with honest verification statuses; 22 ≥ 15 real competitions documented with evidence snippets and URLs; all 4 required research deliverables created.
- **Failed:** None.
- **Not verified:** Dynamic JS-rendered subpages inside the 61 verified domains (deferred to M5 collector runs).

### Definition of Done Progress
- [x] Research deliverables & verified source directory (`≥60` sources, `≥15` real competitions).
- [ ] Remaining milestones M1–M7 in progress.

---

## Milestone 1 — Foundation, Schema, Migrations & Real Research Seed (2026-12-11)

### Decisions & Build
- Created monorepo structure (`apps/api`, `apps/web`, `workers`, `packages/api-client`, `evals`, `research`, `docs`, `infra`, `.github/workflows/ci.yml`, `Makefile`, `.env.example`).
- Authored ADRs: `docs/decisions/ADR-001-local-dev-and-runtime.md`, `docs/decisions/ADR-002-status-and-provenance.md`, plus `docs/architecture.md` (Mermaid diagrams), `docs/database.md` (Mermaid ERD), and `docs/api.md`.
- Implemented all 26 relational SQLAlchemy 2 async tables with composite indexes, soft deletes, date precision columns, structured Sri Lankan eligibility, `field_provenance`, and SQL view `v_competitions_with_status`.
- Generated initial Alembic migration (`7279eb72fe24_initial_schema.py`) and idempotent real-research seeder (`app/db/seed.py`).

### Verification Report (M1)
- `alembic revision --autogenerate -m "initial_schema"` && `alembic upgrade head`: **PASS**
- `python -m app.db.seed`: **PASS** — seeded `9` Sri Lankan provinces, `25` districts, `37` categories/subcategories, `70` research sources, `17` organisations, and `22` real verified competitions (`is_fixture=False`).

---

## Milestones 3, 4, 5 & 6 — Core API, Portals, Discovery Engine, Evals & Personalisation (2026-12-11)

### Build Summary
- **Core API (62 OpenAPI paths under `/api/v1`):** Public discovery feed with cursor pagination, live facet counts, ETag caching, typo-tolerant multilingual search, `⌘K` `/search/suggest`, interactive Sri Lankan eligibility checker, `.ics` calendar export, and newsletter subscribe/unsubscribe.
- **Security & Auth:** Argon2 password hashing, `httpOnly` signed session cookies, double-submit CSRF validation, RBAC (`user`, `organiser`, `reviewer`, `admin`), PDPA No. 9 of 2022 right-to-erasure, SSRF URL + redirect IP validator.
- **Bug Caught & Fixed by TDD:** `test_ssrf_blocks_private_ip_and_redirects` caught that `SSRFBlockedError` inherited from `ValueError` inside `except ValueError: pass` in `validate_public_url`. Fixed root cause by separating IP parsing from forbidden-IP raising.
- **Discovery Engine & Golden Set Evals:** Built `RespectfulFetcher` (`CompetexBot/1.0`, `robots.txt`, ETag, redirect SSRF guard), RSS/Atom/sitemap/HTML parsers, AI + trilingual heuristic extractor with strict literal evidence-span validator, multi-signal reversible deduplicator, and 32-case golden set evaluator.
- **Personalisation & Notifications:** Explainable recommendation scorer, saved competitions, applied tracking, deadline extension notifier, and 7d/1d SMTP reminder dispatcher with Colombo quiet hours and one-click unsubscribe.

### Verification Report (M3–M6)
- `pytest -v --cov=app/services --cov=app/core`: **13 passed, 0 failed, 80% coverage** across `app/core` & `app/services`. All 9 named §16 tests + both E2E backend flows (real `aiosmtpd` SMTP reminder delivery + poster upload → extraction → admin approval → Discover) passed.
- `python -m evals.runner --fail-under-f1 0.90`: **PASS** — `macro_f1: 1.0` across 32 cases (15 real + 17 synthetic, 0 failures).
- `ruff check --config apps/api/pyproject.toml apps/api/app workers evals`: **All checks passed** (0 warnings/errors).
- Live discovery run (`python -m workers.tasks.runner --mode once --limit 6`) on 6 verified real Sri Lankan sources (`uom.lk`, `kln.ac.lk`, `jfn.ac.lk`, `sab.ac.lk`, `esn.ac.lk`, `nibm.lk`): **6/6 HTTP 200**, 2 competition announcements detected and queued in Admin Review Queue with evidence spans.
- OpenAPI client generation (`scripts/export_openapi.py` + `packages/api-client/scripts/generate.mjs`): Exported 62 paths and generated **46 TypeScript interfaces**.

---

## Milestones 2 & 7 — Editorial Precision UI, Production Build, Full-Stack SSR & Hardening (2026-12-11)

### Build Summary
- **Design System (`apps/web/src/styles/tokens.css` & `/design-system`):** OKLCH dark-first near-black navy + warm off-white light tokens, zero raw hex values in components, fluid `clamp()` typography, Lucide icons, `prefers-reduced-motion`, 44px touch targets, WCAG AA contrast, deterministic category SVG art & organiser monograms.
- **Public & Portal Routes Built:**
  - `/` (SSR Homepage with real DB stats, Closing Soon strip, For You personalised row, Featured, Categories bento, Recently Discovered, Active Organisers, Poster CTA)
  - `/discover` (URL-synced facets, mobile bottom sheet with live result count, Grid / List / Calendar / 25-District Sri Lanka SVG Map)
  - `/competitions/[slug]` (Dynamic SSR Open Graph metadata for WhatsApp/LinkedIn/Facebook, sticky registration panel, `.ics` + Google Calendar + WhatsApp Share, interactive "Am I eligible?" checker, Sources & Field Provenance & Change History)
  - `/categories`, `/organisations`, `/organisations/[slug]`, `/about`, `/design-system`, `/auth`, `/dashboard`, `/submit`, `/organiser`, `/admin` (Recharts live analytics, side-by-side Evidence Review Queue, Source Health + 1-click collector run, Organisation verification, AI Eval scoreboard).
- **Trilingual UI (`apps/web/src/i18n/messages.ts`):** 100% key coverage across `en`, `si` (Sinhala), and `ta` (Tamil) for all core navigation & hero strings.
- **Offline-Resilient Font Fix:** Replaced build-time `next/font/google` network fetch (which fails in offline/sandboxed CI) with `<link>` Google Fonts progressive loading + local OS fallbacks (`Iskoola Pota` / `Latha`).

### Final Verification Report (M2 & M7)
- `npm run typecheck` (`tsc --noEmit` strict): **PASS (0 errors)**
- `npm run test` (Vitest): **PASS — 5/5 tests passed**
- `NEXT_PUBLIC_APP_ENV=production npm run build`: **PASS**
  - Production fixture guard: **PASS**
  - First Load JS budgets (target `≤ 180 kB`): `/` = **127 kB**, `/discover` = **130 kB**, `/competitions/[slug]` = **128 kB**, shared = **102 kB**.
- Live full-stack SSR + Open Graph verification (FastAPI on `:8000` + Next.js production server on `:3000`):
  - `API /stats`: `published=22, open=15, closing_soon=2, verified_sources=61`
  - SSR Home contains headline & real competition `Chemistry Olympiad Sri Lanka`: **True**
  - SSR Detail `/competitions/chemistry-olympiad-sri-lanka-cosl-2027` emitted verified `og:title`, `og:description`, and `og:site_name` meta tags for WhatsApp/LinkedIn previews.
  - All tested routes (`/`, `/discover`, `/categories`, `/organisations`, `/about`, `/design-system`, `/submit`, `/auth`) returned **HTTP 200**.
- **Not verified in this environment (documented honestly):**
  - Docker Compose startup (`docker` binary not installed on host; `infra/docker-compose.yml` validated structurally and ready for Docker hosts).
  - Headless Playwright multi-viewport screenshot capture & Lighthouse audit (deferred to CI / host with Playwright browsers installed).
