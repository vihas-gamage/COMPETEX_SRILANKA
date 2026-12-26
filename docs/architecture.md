# COMPETEX Sri Lanka — System Architecture

## 1. High-Level System Architecture

```mermaid
flowchart TB
    subgraph Client["Clients (Mobile-First 4G / Desktop)"]
        Browser["Web Browser / Mobile PWA"]
        WA["WhatsApp / FB / LinkedIn Crawlers (OG Previews)"]
    end

    subgraph Frontend["apps/web — Next.js App Router (TypeScript Strict)"]
        SSR["SSR Pages (Home, Discover, Detail + OG Meta)"]
        UI["Editorial Precision UI (OKLCH Tokens, ⌘K Palette, 4 Views)"]
        Portals["User Dashboard, Organiser Portal, Admin & Review Queue"]
        ClientGen["packages/api-client (Generated from OpenAPI)"]
    end

    subgraph Backend["apps/api — FastAPI (Python 3.10+, Async)"]
        API["REST API /api/v1 (Cursor Pagination, ETag, Rate Limit)"]
        Auth["Argon2 + httpOnly Session + CSRF + RBAC"]
        StatusEngine["Shared Status Engine (Asia/Colombo UTC+05:30)"]
        SearchSvc["Full-Text + Trigram + Multi-Facet Search"]
        RecSvc["Explainable Recommendation Engine"]
        SubSvc["Organiser & Community Link/Poster Submissions"]
    end

    subgraph Workers["workers — Discovery, Extraction & Notification Engine"]
        Sched["Scheduler (Per-Source Frequency + Jitter + Backoff)"]
        Fetch["Respectful Fetcher (SSRF Guard, robots.txt, ETag)"]
        Extract["AI Extraction Layer (Pydantic Schema + Evidence Spans + OCR)"]
        Dedupe["Multi-Signal Deduplicator (Trigram + URL + Vector)"]
        Monitor["Deadline & Change Monitor + Email Digests"]
    end

    subgraph Data["Persistence & Services"]
        PG["PostgreSQL 16 (pg_trgm, pgvector, GIN tsvector, SQL Views)"]
        Redis["Redis (Broker, Rate Limits, robots.txt Cache)"]
        Mail["Email Provider (Mailpit Dev / Resend / SES)"]
        LLM["AI Provider Interface (Anthropic Claude / Heuristic Fallback)"]
    end

    Browser --> SSR
    WA --> SSR
    SSR --> API
    UI --> ClientGen --> API
    Portals --> ClientGen
    API --> Auth
    API --> StatusEngine
    API --> SearchSvc
    API --> RecSvc
    API --> SubSvc
    API --> PG
    API --> Redis
    Sched --> Fetch --> Extract --> Dedupe --> PG
    Extract --> LLM
    Monitor --> StatusEngine
    Monitor --> PG
    Monitor --> Mail
```

## 2. Intelligent Discovery Pipeline

```mermaid
flowchart LR
    S1["1. Schedule\n(Jitter + Backoff)"] --> S2["2. Fetch\n(SSRF Guard + robots.txt + ETag)"]
    S2 --> S3["3. Snapshot\n(Normalised Text + SHA-256 Hash)"]
    S3 -->|"Unchanged"| Skip["Skip"]
    S3 -->|"Changed / New"| S4["4. Detect\n(Keyword Pre-filter + Relevance)"]
    S4 -->|"Not Competition"| Skip
    S4 -->|"SL Relevant"| S5["5. Extract\n(LLM / OCR + Evidence Spans)"]
    S5 --> S6["6. Validate\n(Literal Substring Check + Dates + URL)"]
    S6 --> S7["7. Deduplicate\n(Norm Title + Trigram + URL + Vector)"]
    S7 -->|"Match"| Merge["Merge Sources & Log Decision"]
    S7 -->|"New"| S8{"8. Confidence & Trust?"}
    S8 -->|"High + Trusted + No Conflict"| AutoPub["Publish as source_confirmed"]
    S8 -->|"Uncertain / Community / Conflict"| Review["Human Review Queue"]
    AutoPub --> S9["9. Monitor\n(Detect Extensions / Removals)"]
    Review -->|"Admin Approves"| Verified["Publish (source_confirmed / officially_verified)"]
```

## 3. Core Invariants
1. **Truth & Provenance:** Every extracted fact links to `field_provenance(source_id, evidence_text)`. Unbacked fields are dropped to `null`.
2. **Asia/Colombo Timezone:** All timestamps stored in UTC; date-only deadlines expire at `23:59:59+05:30` and never fabricate clock times in UI.
3. **Expired Never Open:** Enforced identically in Python (`status_engine.py`) and SQL (`v_competitions_with_status`).
4. **Zero Fixture Leak:** `is_fixture = true` records are strictly excluded in `APP_ENV=production`.
5. **SSRF Hardening:** All user-supplied and redirected URLs are IP-validated against private/loopback/link-local ranges before connection.
