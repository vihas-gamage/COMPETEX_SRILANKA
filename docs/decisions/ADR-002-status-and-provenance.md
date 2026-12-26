# ADR-002: Shared Asia/Colombo Deadline Status Engine & Field-Level Provenance

- **Date:** 2026-12-11
- **Status:** Accepted

## Context
Sri Lankan competition announcements frequently publish date-only deadlines ("closes 14 December 2026"), extend deadlines after launch, and separate registration deadlines from competition finale dates by several months. Stale listings destroy user trust.

## Decision
1. **Single source of truth for status (`app/services/status_engine.py` + SQL view `v_competitions_with_status`):**
   - All timestamps are stored as UTC (`DateTime(timezone=True)`).
   - A date-only deadline (`registration_deadline_precision == "day"`) is normalized to `23:59:59+05:30` (`Asia/Colombo`) — i.e., `18:29:59 UTC` of that date — and displayed in UI without an invented clock time (e.g., *"by 14 Dec 2026"*).
   - Computed statuses: `cancelled` / `postponed` (explicit overrides), otherwise derived strictly from `(now_colombo, registration_start, registration_deadline, competition_start, competition_end)`:
     - `closed` / `completed` if registration deadline has passed (`now > effective_deadline`) — **never** returned in `open`, `closing_soon`, `featured-as-open`, recommendations, or deadline reminders.
     - `closing_soon` if registration is open and `0 < (effective_deadline - now) <= 14 days`.
     - `upcoming` if `registration_start` is in the future.
     - `open` if registration is currently open (including when `registration_deadline` is `null`/`unknown` and event has not completed).
     - Event dates passing **do not** close registration if `registration_deadline` is explicitly still in the future; conversely, registration closing does not mark an ongoing multi-month competition as completed before `competition_end`.
2. **Field-level provenance (`field_provenance`):** Every extracted or seeded fact stores `(competition_id, field_name, field_value, source_id, evidence_text, confidence, extracted_at)`. During automated extraction, any field whose `evidence_text` is not a literal substring of the source snapshot is deterministically dropped (`null`).
3. **Production fixture guard:** Seed/test fixtures carry `is_fixture = true`. In `APP_ENV=production`, queries enforce `is_fixture == False` at the repository boundary and a startup/build guard refuses fixture rendering.

## Consequences
- Guarantees §2.1, §2.2, §2.6, and §2.7 structurally across SQL, API, workers, and UI.
