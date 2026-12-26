import math
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from difflib import SequenceMatcher

from app.models.competitions import Competition, CompetitionSource, CompetitionUpdate
from app.models.sources import DedupeDecision
from app.services.text_utils import canonicalize_url, normalize_title
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _char_trigrams(text: str) -> set[str]:
    padded = f"  {normalize_title(text)}  "
    if len(padded) < 3:
        return {padded}
    return {padded[i : i + 3] for i in range(len(padded) - 2)}


def trigram_similarity(a: str, b: str) -> float:
    ta, tb = _char_trigrams(a), _char_trigrams(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def token_cosine_similarity(a: str, b: str) -> float:
    ca = Counter(re.findall(r"[a-z0-9\u0d80-\u0dff\u0b80-\u0bff]+", a.lower()))
    cb = Counter(re.findall(r"[a-z0-9\u0d80-\u0dff\u0b80-\u0bff]+", b.lower()))
    if not ca or not cb:
        return 0.0
    dot = sum(ca[k] * cb[k] for k in set(ca) & set(cb))
    na = math.sqrt(sum(v * v for v in ca.values()))
    nb = math.sqrt(sum(v * v for v in cb.values()))
    return dot / (na * nb) if na and nb else 0.0


@dataclass
class DedupeScore:
    score: float
    signals: dict[str, float | bool]
    verdict: str  # auto_merge | review | distinct


def score_duplicate_pair(
    *,
    title_a: str,
    title_b: str,
    organiser_a: str = "",
    organiser_b: str = "",
    url_a: str | None = None,
    url_b: str | None = None,
    deadline_a: datetime | None = None,
    deadline_b: datetime | None = None,
) -> DedupeScore:
    na, nb = normalize_title(title_a), normalize_title(title_b)
    exact_title = na == nb and bool(na)
    trgm = trigram_similarity(title_a, title_b)
    seq = SequenceMatcher(None, na, nb).ratio()
    cos = token_cosine_similarity(title_a, title_b)
    org_sim = trigram_similarity(organiser_a, organiser_b) if (organiser_a and organiser_b) else 0.0

    ca, cb = canonicalize_url(url_a), canonicalize_url(url_b)
    same_url = bool(ca and cb and ca == cb and len(ca.split("/")) > 3)

    same_deadline = False
    if deadline_a and deadline_b:
        same_deadline = abs((deadline_a.date() - deadline_b.date()).days) <= 2

    score = 0.45 * max(trgm, seq) + 0.25 * cos + 0.15 * org_sim
    if exact_title:
        score = max(score, 0.96)
    if same_url:
        score = min(1.0, score + 0.25)
    if same_deadline:
        score = min(1.0, score + 0.10)

    if score >= 0.80:
        verdict = "auto_merge"
    elif score >= 0.55:
        verdict = "review"
    else:
        verdict = "distinct"

    return DedupeScore(
        score=round(score, 3),
        signals={
            "exact_title": exact_title,
            "trigram": round(trgm, 3),
            "sequence": round(seq, 3),
            "token_cosine": round(cos, 3),
            "organiser_sim": round(org_sim, 3),
            "same_canonical_url": same_url,
            "same_deadline_window": same_deadline,
        },
        verdict=verdict,
    )


async def merge_competitions(
    session: AsyncSession,
    *,
    primary_id: str,
    duplicate_id: str,
    actor_user_id: str | None = None,
    similarity_score: float = 0.95,
    signals: dict | None = None,
) -> DedupeDecision:
    """
    Merge duplicate competition into primary while retaining ALL supporting source URLs.
    Stores a reversible snapshot so admins can undo/split the merge later.
    """
    primary = await session.get(Competition, primary_id)
    duplicate = await session.get(Competition, duplicate_id)
    if not primary or not duplicate:
        raise ValueError("Both primary and duplicate competitions must exist")
    if primary.id == duplicate.id:
        raise ValueError("Cannot merge a competition into itself")

    existing_urls = {s.source_url for s in primary.sources}
    moved_source_urls: list[str] = []

    dup_sources = (
        await session.execute(select(CompetitionSource).where(CompetitionSource.competition_id == duplicate.id))
    ).scalars().all()

    for ds in dup_sources:
        if ds.source_url not in existing_urls:
            session.add(
                CompetitionSource(
                    competition_id=primary.id,
                    source_id=ds.source_id,
                    source_name=ds.source_name,
                    source_url=ds.source_url,
                    is_primary=False,
                    last_checked_at=ds.last_checked_at,
                )
            )
            existing_urls.add(ds.source_url)
            moved_source_urls.append(ds.source_url)

    # Also ensure duplicate's official_source_url is preserved
    if duplicate.official_source_url and duplicate.official_source_url not in existing_urls:
        session.add(
            CompetitionSource(
                competition_id=primary.id,
                source_name=duplicate.organiser.name if duplicate.organiser else "Merged source",
                source_url=duplicate.official_source_url,
                is_primary=False,
                last_checked_at=duplicate.last_verified_at,
            )
        )
        moved_source_urls.append(duplicate.official_source_url)

    snapshot = {
        "duplicate_was_published": duplicate.is_published,
        "duplicate_deleted_at": duplicate.deleted_at.isoformat() if duplicate.deleted_at else None,
        "moved_source_urls": moved_source_urls,
    }

    now = datetime.now(timezone.utc)
    duplicate.merged_into_id = primary.id
    duplicate.is_published = False
    duplicate.deleted_at = now

    decision = DedupeDecision(
        primary_competition_id=primary.id,
        duplicate_competition_id=duplicate.id,
        candidate_title=duplicate.title,
        candidate_source_url=duplicate.official_source_url,
        similarity_score=similarity_score,
        signals_json=signals or {},
        decision="merged",
        decided_by_user_id=actor_user_id,
        reversible_snapshot=snapshot,
    )
    session.add(decision)
    session.add(
        CompetitionUpdate(
            competition_id=primary.id,
            change_type="source_merged",
            field_name="sources",
            old_value=None,
            new_value=", ".join(moved_source_urls) or duplicate.official_source_url,
            summary=f"Merged duplicate listing '{duplicate.title}' and retained {len(moved_source_urls)} supporting source(s).",
            source_url=duplicate.official_source_url,
            detected_at=now,
        )
    )
    await session.flush()
    return decision


async def split_merged_decision(
    session: AsyncSession,
    *,
    decision_id: str,
    actor_user_id: str | None = None,
) -> DedupeDecision:
    decision = await session.get(DedupeDecision, decision_id)
    if not decision or decision.decision != "merged":
        raise ValueError("Merged dedupe decision not found")

    if decision.duplicate_competition_id:
        dup = await session.get(Competition, decision.duplicate_competition_id)
        if dup:
            snap = decision.reversible_snapshot or {}
            dup.merged_into_id = None
            dup.is_published = bool(snap.get("duplicate_was_published", True))
            dup.deleted_at = None

    decision.decision = "split"
    decision.decided_by_user_id = actor_user_id
    await session.flush()
    return decision
