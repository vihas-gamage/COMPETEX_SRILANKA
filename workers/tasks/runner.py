import argparse
import asyncio
import json
import time
from datetime import datetime, timezone

from app.core.database import AsyncSessionLocal
from app.models.competitions import Competition
from app.models.sources import (
    DedupeDecision,
    DiscoveryJob,
    ExtractionRun,
    ReviewTask,
    Source,
    SourceMonitoringLog,
    SourceSnapshot,
)
from app.services.notification_service import dispatch_deadline_reminders
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from workers.collectors.fetcher import RespectfulFetcher
from workers.collectors.parsers import (
    compute_text_hash,
    discover_rss_links,
    normalize_html_to_text,
    parse_rss_or_atom,
)
from workers.dedupe.deduplicator import score_duplicate_pair
from workers.extraction.extractor import extract_competition_from_text


async def run_source_discovery(
    session: AsyncSession,
    source: Source,
    *,
    fetcher: RespectfulFetcher | None = None,
    max_items: int = 8,
) -> dict:
    """
    Execute the full idempotent discovery pipeline on a single registered source:
    Fetch -> Snapshot -> Detect -> Extract -> Validate -> Dedupe Check -> Review Queue.
    """
    started = time.perf_counter()
    now = datetime.now(timezone.utc)
    fetcher = fetcher or RespectfulFetcher(min_host_interval=0.5)

    job = DiscoveryJob(source_id=source.id, job_type="source_crawl", status="running", started_at=now)
    session.add(job)
    await session.flush()

    stats = {
        "source_id": source.id,
        "source_name": source.name,
        "url": source.url,
        "http_status": None,
        "items_scanned": 0,
        "competitions_detected": 0,
        "review_tasks_created": 0,
        "dedupe_candidates_logged": 0,
        "skipped_unchanged": 0,
        "error": None,
    }

    try:
        res = await fetcher.fetch(source.url, etag=source.etag, last_modified=source.last_modified_header)
        stats["http_status"] = res.status_code
        source.last_checked_at = now

        if not res.robots_allowed:
            source.robots_allows = "no"
            raise RuntimeError("Blocked by robots.txt")

        if res.not_modified:
            stats["skipped_unchanged"] += 1
            source.last_successful_at = now
            source.consecutive_failures = 0
        elif 200 <= res.status_code < 400:
            source.etag = res.etag
            source.last_modified_header = res.last_modified
            source.last_successful_at = now
            source.consecutive_failures = 0
            source.health_score = min(1.0, round(source.health_score + 0.1, 2))

            candidates: list[tuple[str, str, str]] = []  # (title, url, text)
            if "xml" in res.content_type.lower() or res.body_text.lstrip().startswith("<?xml"):
                for item in parse_rss_or_atom(res.body_text)[:max_items]:
                    candidates.append((item.title, item.url, item.summary_text))
            else:
                rss_urls = discover_rss_links(res.body_text, res.final_url)
                if rss_urls and source.discovery_method == "rss":
                    try:
                        feed_res = await fetcher.fetch(rss_urls[0])
                        if 200 <= feed_res.status_code < 400:
                            for item in parse_rss_or_atom(feed_res.body_text)[:max_items]:
                                candidates.append((item.title, item.url, item.summary_text))
                    except Exception:
                        pass
                if not candidates:
                    page_title, clean_text = normalize_html_to_text(res.body_text)
                    candidates.append((page_title or source.name, res.final_url, clean_text[:6000]))

            existing_comps = (
                await session.execute(select(Competition).where(Competition.deleted_at.is_(None)))
            ).scalars().all()

            for c_title, c_url, c_text in candidates:
                stats["items_scanned"] += 1
                if not c_text.strip():
                    continue
                text_hash = compute_text_hash(c_text)
                existing_snap = (
                    await session.execute(
                        select(SourceSnapshot).where(
                            SourceSnapshot.fetched_url == c_url,
                            SourceSnapshot.content_hash == text_hash,
                        )
                    )
                ).scalar_one_or_none()
                if existing_snap:
                    stats["skipped_unchanged"] += 1
                    continue

                snap = SourceSnapshot(
                    source_id=source.id,
                    fetched_url=c_url,
                    http_status=res.status_code,
                    content_hash=text_hash,
                    normalized_text=c_text[:15000],
                    title_hint=c_title[:280],
                    fetched_at=now,
                )
                session.add(snap)
                await session.flush()

                extracted = await extract_competition_from_text(c_text, source_url=c_url)
                run_row = ExtractionRun(
                    snapshot_id=snap.id,
                    provider=extracted.provider,
                    model_name=extracted.model_name,
                    content_hash=text_hash,
                    is_competition=extracted.is_competition,
                    is_sri_lanka_relevant=extracted.is_sri_lanka_relevant,
                    overall_confidence=extracted.overall_confidence,
                    extracted_payload=extracted.model_dump(mode="json"),
                    dropped_fields=extracted.dropped_fields,
                    input_tokens=extracted.input_tokens,
                    output_tokens=extracted.output_tokens,
                    estimated_cost_usd=extracted.estimated_cost_usd,
                )
                session.add(run_row)
                await session.flush()

                if not (extracted.is_competition and extracted.is_sri_lanka_relevant):
                    continue
                stats["competitions_detected"] += 1

                # Check duplicates against existing competitions
                cand_title = str(extracted.title.value or c_title)
                cand_org = str(extracted.organiser.value or source.name)
                best_match = None
                best_score = 0.0
                best_signals = {}
                for ec in existing_comps:
                    ds = score_duplicate_pair(
                        title_a=cand_title,
                        title_b=ec.title,
                        organiser_a=cand_org,
                        organiser_b=ec.organiser.name if ec.organiser else "",
                        url_a=str(extracted.registration_url.value or c_url),
                        url_b=ec.registration_url or ec.official_source_url,
                    )
                    if ds.score > best_score:
                        best_score = ds.score
                        best_match = ec
                        best_signals = ds.signals

                if best_match and best_score >= 0.55:
                    session.add(
                        DedupeDecision(
                            primary_competition_id=best_match.id,
                            candidate_title=cand_title,
                            candidate_source_url=c_url,
                            similarity_score=best_score,
                            signals_json=best_signals,
                            decision="candidate",
                        )
                    )
                    stats["dedupe_candidates_logged"] += 1

                # Route to human review queue with highlighted evidence
                evidence_map = {}
                for fname in ("title", "organiser", "category_slug", "eligibility", "registration_deadline", "format", "prize_summary", "registration_url"):
                    ef = getattr(extracted, fname)
                    if ef.evidence_text:
                        evidence_map[fname] = ef.evidence_text

                session.add(
                    ReviewTask(
                        task_type="extraction",
                        status="pending",
                        extraction_run_id=run_row.id,
                        source_url=c_url,
                        raw_source_text=c_text[:8000],
                        proposed_payload=extracted.model_dump(mode="json"),
                        evidence_map=evidence_map,
                        confidence=extracted.overall_confidence,
                        reason=f"Auto-discovered from {source.name} (confidence {extracted.overall_confidence:.2f})",
                    )
                )
                stats["review_tasks_created"] += 1
        else:
            raise RuntimeError(f"HTTP {res.status_code}")

        duration_ms = int((time.perf_counter() - started) * 1000)
        job.status = "succeeded"
        job.finished_at = datetime.now(timezone.utc)
        job.stats_json = stats
        session.add(
            SourceMonitoringLog(
                source_id=source.id,
                status="succeeded",
                http_status=stats["http_status"],
                items_found=stats["items_scanned"],
                items_changed=stats["competitions_detected"],
                duration_ms=duration_ms,
            )
        )
    except Exception as exc:
        duration_ms = int((time.perf_counter() - started) * 1000)
        stats["error"] = str(exc)[:300]
        source.consecutive_failures += 1
        source.health_score = max(0.0, round(source.health_score - 0.15, 2))
        job.status = "failed"
        job.finished_at = datetime.now(timezone.utc)
        job.error_message = stats["error"]
        job.stats_json = stats
        session.add(
            SourceMonitoringLog(
                source_id=source.id,
                status="failed",
                http_status=stats["http_status"],
                items_found=stats["items_scanned"],
                items_changed=0,
                duration_ms=duration_ms,
                error_message=stats["error"],
            )
        )

    await session.flush()
    return stats


async def run_batch_discovery(limit: int = 5) -> list[dict]:
    async with AsyncSessionLocal() as session:
        sources = (
            await session.execute(
                select(Source)
                .where(Source.status == "verified", Source.is_enabled.is_(True))
                .order_by(Source.discovery_method.asc())
                .limit(limit)
            )
        ).scalars().all()

        results = []
        fetcher = RespectfulFetcher(min_host_interval=0.5)
        for src in sources:
            res = await run_source_discovery(session, src, fetcher=fetcher)
            results.append(res)
        await dispatch_deadline_reminders(session)
        await session.commit()
        return results


def main() -> None:
    parser = argparse.ArgumentParser(description="COMPETEX Discovery & Monitoring Worker")
    parser.add_argument("--mode", choices=["once", "worker", "scheduler"], default="once")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()

    if args.mode == "once":
        results = asyncio.run(run_batch_discovery(limit=args.limit))
        print(json.dumps(results, indent=2))
    else:
        async def _loop():
            while True:
                await run_batch_discovery(limit=args.limit)
                await asyncio.sleep(3600)

        asyncio.run(_loop())


if __name__ == "__main__":
    main()
