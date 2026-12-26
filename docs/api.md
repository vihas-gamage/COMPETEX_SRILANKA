# COMPETEX Sri Lanka — REST API Reference

- **Base URL (local):** `http://localhost:8000/api/v1`
- **Interactive OpenAPI / Swagger UI:** `http://localhost:8000/docs`
- **OpenAPI JSON Schema:** `http://localhost:8000/openapi.json`
- **Generated TypeScript Client:** `packages/api-client/`

## Error Envelope

All non-2xx responses use a consistent structure:

```json
{
  "code": "VALIDATION_ERROR",
  "message": "Human-readable error description",
  "details": {},
  "request_id": "req_01J..."
}
```

## Endpoint Map

### Public Discovery & Metadata
- `GET /health` — Liveness probe
- `GET /ready` — Readiness probe (DB connectivity)
- `GET /api/v1/stats` — Real database statistics with `updated_at` timestamp
- `GET /api/v1/competitions` — Cursor-paginated discovery feed (filters: `q`, `category`, `subcategory`, `education_level`, `al_stream`, `province`, `district`, `format`, `fee_type`, `has_prize`, `status`, `closing_soon`, `newly_announced`, `organiser_id`, `verification_status`, `sort`) + `ETag`
- `GET /api/v1/competitions/featured` — Featured currently-open competitions
- `GET /api/v1/competitions/closing-soon` — Competitions closing within 14 days (strictly excludes expired)
- `GET /api/v1/competitions/recent` — Recently discovered competitions
- `GET /api/v1/competitions/{slug}` — Full competition detail
- `GET /api/v1/competitions/{slug}/sources` — Supporting sources, field provenance evidence, and change history
- `GET /api/v1/competitions/{slug}/ics` — Downloadable `.ics` calendar file (Asia/Colombo)
- `GET /api/v1/categories` — Full category tree with live open competition counts
- `GET /api/v1/organisations` & `GET /api/v1/organisations/{id}` — Organiser directory & profile
- `GET /api/v1/geo/provinces` & `GET /api/v1/geo/districts` — Sri Lanka's 9 provinces & 25 districts with open counts
- `GET /api/v1/search` & `GET /api/v1/search/suggest` — Typo-tolerant multilingual search & ⌘K autocomplete
- `POST /api/v1/eligibility/check` — Evaluate "Am I eligible?" against a profile or input
- `POST /api/v1/newsletter/subscribe` & `GET /api/v1/newsletter/unsubscribe`

### Authentication & Personalisation
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`
- `POST /api/v1/auth/password-reset/request`, `POST /api/v1/auth/password-reset/confirm`
- `GET /api/v1/auth/google` (disabled adapter unless `GOOGLE_CLIENT_ID` configured)
- `GET /api/v1/users/me`, `PUT /api/v1/users/me/profile`, `DELETE /api/v1/users/me` (PDPA right to erasure)
- `GET /api/v1/users/me/saved`, `POST /api/v1/users/me/saved`, `DELETE /api/v1/users/me/saved/{competition_id}`
- `GET /api/v1/users/me/collections`, `POST /api/v1/users/me/collections`
- `POST /api/v1/users/me/tracking/{competition_id}` (viewed / applied / completed)
- `GET /api/v1/users/me/recommendations` — Explainable recommendations with reason strings
- `GET /api/v1/notifications`, `POST /api/v1/notifications/{id}/read`, `PUT /api/v1/notifications/preferences`

### Community & Organiser Submissions
- `POST /api/v1/submissions/link` — SSRF-guarded link submission → extraction → review queue
- `POST /api/v1/submissions/poster` — Poster image upload → OCR/extraction → review queue
- `POST /api/v1/organiser/organisation` — Create organiser profile (unverified by default)
- `POST /api/v1/organiser/competitions`, `PUT /api/v1/organiser/competitions/{id}`
- `POST /api/v1/organiser/verification-request` — Submit domain/official page evidence for admin approval

### Administration & Operations (`admin` / `reviewer`)
- `GET /api/v1/admin/competitions`, `POST /api/v1/admin/competitions`, `PUT /api/v1/admin/competitions/{id}`
- `POST /api/v1/admin/competitions/{id}/verify`
- `GET /api/v1/admin/review-queue`, `POST /api/v1/admin/review-tasks/{id}/decide`
- `GET /api/v1/admin/sources`, `POST /api/v1/admin/sources`, `PUT /api/v1/admin/sources/{id}`, `POST /api/v1/admin/sources/{id}/run`
- `GET /api/v1/admin/dedupe/candidates`, `POST /api/v1/admin/dedupe/merge`, `POST /api/v1/admin/dedupe/split`
- `GET /api/v1/admin/organisations`, `POST /api/v1/admin/organisations/{id}/verify`, `POST /api/v1/admin/organisations/{id}/suspend`
- `GET /api/v1/admin/analytics`, `GET /api/v1/admin/audit-logs`, `GET /api/v1/admin/evals/latest`
