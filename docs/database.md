# COMPETEX Sri Lanka — Database Design

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ USER_ROLES : has
    USERS ||--o| USER_PROFILES : owns
    USERS ||--o{ SAVED_COMPETITIONS : saves
    USERS ||--o{ USER_COLLECTIONS : creates
    USERS ||--o{ USER_COMPETITION_TRACKING : tracks
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o| USER_NOTIFICATION_PREFERENCES : configures
    USERS ||--o{ COMMUNITY_SUBMISSIONS : submits
    USERS ||--o{ AUDIT_LOGS : performs

    PROVINCES ||--o{ DISTRICTS : contains
    DISTRICTS ||--o{ COMPETITIONS : hosts
    DISTRICTS ||--o{ USER_PROFILES : resides_in

    ORGANISATIONS ||--o{ ORGANISATION_VERIFICATIONS : undergoes
    ORGANISATIONS ||--o{ COMPETITIONS : organises
    ORGANISATIONS ||--o{ SOURCES : publishes

    CATEGORIES ||--o{ CATEGORIES : parent_of
    CATEGORIES ||--o{ COMPETITIONS : primary_category
    COMPETITIONS ||--o{ COMPETITION_CATEGORIES : tagged_with
    CATEGORIES ||--o{ COMPETITION_CATEGORIES : maps_to

    COMPETITIONS ||--o{ COMPETITION_SOURCES : backed_by
    SOURCES ||--o{ COMPETITION_SOURCES : supplies
    SOURCES ||--o{ SOURCE_SNAPSHOTS : captures
    SOURCES ||--o{ SOURCE_MONITORING_LOGS : logs
    SOURCES ||--o{ DISCOVERY_JOBS : runs

    COMPETITIONS ||--o{ FIELD_PROVENANCE : proves
    SOURCES ||--o{ FIELD_PROVENANCE : evidences
    COMPETITIONS ||--o{ COMPETITION_UPDATES : records_history
    COMPETITIONS ||--o{ COMPETITION_DOCUMENTS : attaches
    COMPETITIONS ||--o{ REVIEW_TASKS : queued_for
    COMPETITIONS ||--o{ DEDUPE_DECISIONS : evaluated_in
    SOURCE_SNAPSHOTS ||--o{ EXTRACTION_RUNS : processed_by
```

## 2. Computed Status & SQL View (`v_competitions_with_status`)

Rather than trusting a manually toggled `status` column that goes stale overnight, COMPETEX derives status dynamically in `Asia/Colombo` (`UTC+05:30`):

- Explicit admin/organiser overrides `postponed` and `cancelled` take top precedence.
- A date-only deadline (`registration_deadline_precision = 'day'`) is stored as `YYYY-MM-DDT18:29:59Z` (`23:59:59+05:30`).
- If `registration_deadline IS NOT NULL` and `now_utc > registration_deadline`:
  - If `competition_end IS NOT NULL` and `now_utc > competition_end`: `completed`
  - Else if `competition_start IS NOT NULL` and `now_utc >= competition_start`: `ongoing`
  - Else: `closed`
- If `registration_start IS NOT NULL` and `now_utc < registration_start`: `upcoming`
- If `registration_deadline IS NOT NULL` and `registration_deadline - now_utc <= 14 days`: `closing_soon`
- Otherwise (including `registration_deadline IS NULL` when `competition_end` has not passed): `open` (or `completed` if `competition_end` has passed and no future registration deadline exists).

Crucial guarantee: **a competition with a passed `registration_deadline` can never resolve to `open`, `closing_soon`, or `upcoming`.** Conversely, if `competition_start` has passed for a multi-phase event while `registration_deadline` is still in the future (e.g., rolling stage registration), registration remains `open` / `closing_soon`.

## 3. Search & Indexing Strategy (PostgreSQL Production)

- **Weighted Full-Text Search:** GIN index on `to_tsvector('english', title || ' ' || short_description) || to_tsvector('simple', title || ' ' || eligibility_notes)` so Sinhala, Tamil, and transliterated terms (e.g., *Sahasak Nimavum*, *Soba Seya*) match cleanly alongside English stemming.
- **Trigram Fuzzy Search:** `pg_trgm` GIN indexes on `competitions.title` and `organisations.name` for typo-tolerant autocomplete (`GET /api/v1/search/suggest`) and duplicate candidate matching.
- **Vector Embeddings:** `pgvector` column (`embedding_json` fallback in SQLite) for semantic duplicate detection and recommendation similarity.
- **Composite Hot Indexes:** `(verification_status, registration_deadline)`, `(is_fixture, deleted_at, registration_deadline)`, `(primary_category_id, registration_deadline)`.

## 4. Provenance & Verification Levels

| `verification_status` | Meaning | Who Can Grant |
|---|---|---|
| `officially_verified` | Confirmed against official organiser domain or verified organiser account | Human admin/reviewer or verified organiser |
| `source_confirmed` | Extracted with literal evidence from a trusted verified source | High-confidence discovery pipeline or reviewer |
| `community_submitted` | Submitted by a community member via link or poster; awaiting review | Community submission flow |
| `needs_review` | Conflicting source dates, low extraction confidence, or incomplete data | Pipeline / monitor conflict detector |
| `archived` | Historical or removed competition | Admin / expiry archive job |
