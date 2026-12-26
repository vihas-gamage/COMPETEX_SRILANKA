import json
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles, serialize_competition_card, verify_csrf_if_cookie_auth
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import SSRFBlockedError, validate_public_url
from app.models import (
    AuditLog,
    Category,
    CommunitySubmission,
    Competition,
    CompetitionSource,
    CompetitionUpdate,
    DedupeDecision,
    DiscoveryJob,
    FieldProvenance,
    Organisation,
    OrganisationVerification,
    ReviewTask,
    SavedCompetition,
    Source,
    SourceMonitoringLog,
    User,
)
from app.schemas.competitions import CompetitionCardOut
from app.schemas.portals import (
    CompetitionWriteIn,
    DedupeMergeIn,
    DedupeSplitIn,
    ReviewDecisionIn,
    SourceWriteIn,
)
from app.services.audit_service import record_audit
from app.services.status_engine import compute_competition_status, normalize_deadline
from app.services.text_utils import canonicalize_url, normalize_title, slugify
from workers.dedupe.deduplicator import merge_competitions, split_merged_decision
from workers.monitoring.monitor import apply_deadline_update
from workers.tasks.runner import run_source_discovery

router = APIRouter(prefix="/admin", tags=["Admin & Moderation"])
admin_or_reviewer = require_roles("admin", "reviewer")
admin_only = require_roles("admin")


@router.get("/competitions", response_model=list[CompetitionCardOut])
async def admin_list_competitions(
    _actor: User = Depends(admin_or_reviewer),
    db: AsyncSession = Depends(get_db),
):
    comps = (
        await db.execute(select(Competition).where(Competition.deleted_at.is_(None)).order_by(Competition.created_at.desc()))
    ).scalars().all()
    return [serialize_competition_card(c) for c in comps]


@router.post("/competitions", response_model=CompetitionCardOut, status_code=201)
async def admin_create_competition(
    payload: CompetitionWriteIn,
    request: Request,
    actor: User = Depends(admin_or_reviewer),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    org = await db.get(Organisation, payload.organiser_id)
    if not org:
        raise AppError(code="INVALID_ORGANISER", message="Organisation not found.", status_code=400)
    cat = (await db.execute(select(Category).where(Category.slug == payload.primary_category_slug))).scalar_one_or_none()
    if not cat:
        raise AppError(code="INVALID_CATEGORY", message="Category not found.", status_code=400)
    subcat = None
    if payload.subcategory_slug:
        subcat = (await db.execute(select(Category).where(Category.slug == payload.subcategory_slug))).scalar_one_or_none()

    base_slug = slugify(payload.title)
    slug = base_slug
    idx = 2
    while (await db.execute(select(Competition).where(Competition.slug == slug))).scalar_one_or_none():
        slug = f"{base_slug}-{idx}"
        idx += 1

    norm_dl = normalize_deadline(payload.registration_deadline, payload.registration_deadline_precision)
    comp = Competition(
        slug=slug,
        title=payload.title.strip(),
        normalized_title=normalize_title(payload.title),
        short_description=payload.short_description.strip(),
        description=payload.description.strip(),
        rules_summary=payload.rules_summary,
        organiser_id=org.id,
        primary_category_id=cat.id,
        subcategory_id=subcat.id if subcat else None,
        eligibility_summary=payload.eligibility_summary.strip(),
        education_levels=payload.education_levels,
        al_streams=payload.al_streams,
        min_age=payload.min_age,
        max_age=payload.max_age,
        participation_type=payload.participation_type,
        team_min=payload.team_min,
        team_max=payload.team_max,
        scope=payload.scope,
        location_text=payload.location_text,
        province_code=payload.province_code,
        district_code=payload.district_code,
        format=payload.format,
        is_free=payload.is_free,
        registration_fee=payload.registration_fee,
        fee_currency=payload.fee_currency,
        prize_amount=payload.prize_amount,
        prize_currency=payload.prize_currency,
        prize_summary=payload.prize_summary,
        registration_start=payload.registration_start,
        registration_start_precision=payload.registration_start_precision,
        registration_deadline=norm_dl,
        registration_deadline_precision=payload.registration_deadline_precision,
        competition_start=payload.competition_start,
        competition_start_precision=payload.competition_start_precision,
        competition_end=payload.competition_end,
        competition_end_precision=payload.competition_end_precision,
        registration_url=payload.registration_url,
        canonical_registration_url=canonicalize_url(payload.registration_url),
        official_source_url=payload.official_source_url,
        status_override=payload.status_override,
        verification_status="source_confirmed",
        featured=payload.featured,
        is_published=True,
        last_verified_at=datetime.now(timezone.utc),
    )
    db.add(comp)
    await db.flush()
    db.add(
        CompetitionSource(
            competition_id=comp.id,
            source_name=org.name,
            source_url=payload.official_source_url,
            is_primary=True,
            last_checked_at=datetime.now(timezone.utc),
        )
    )
    await record_audit(
        db,
        actor_user_id=actor.id,
        action="competition.create",
        entity_type="competition",
        entity_id=comp.id,
        after={"title": comp.title, "slug": comp.slug},
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    await db.refresh(comp)
    return serialize_competition_card(comp)


@router.put("/competitions/{competition_id}", response_model=CompetitionCardOut)
async def admin_update_competition(
    competition_id: str,
    payload: dict,
    request: Request,
    actor: User = Depends(admin_or_reviewer),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    comp = await db.get(Competition, competition_id)
    if not comp or comp.deleted_at is not None:
        raise AppError(code="NOT_FOUND", message="Competition not found.", status_code=404)

    before = {"title": comp.title, "deadline": str(comp.registration_deadline), "verification_status": comp.verification_status}

    # Deadline changes go through monitoring service to log history & notify savers
    if "registration_deadline" in payload and payload["registration_deadline"]:
        new_dt = datetime.fromisoformat(str(payload["registration_deadline"]).replace("Z", "+00:00"))
        await apply_deadline_update(
            db,
            comp,
            new_deadline=new_dt,
            new_precision=payload.get("registration_deadline_precision"),
        )

    allowed_direct = {
        "title", "short_description", "description", "eligibility_summary", "featured",
        "is_published", "status_override", "prize_summary", "registration_url", "location_text", "format",
    }
    for k, v in payload.items():
        if k in allowed_direct:
            setattr(comp, k, v)
            if k == "title":
                comp.normalized_title = normalize_title(str(v))

    await record_audit(
        db,
        actor_user_id=actor.id,
        action="competition.update",
        entity_type="competition",
        entity_id=comp.id,
        before=before,
        after={"title": comp.title, "deadline": str(comp.registration_deadline)},
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    await db.refresh(comp)
    return serialize_competition_card(comp)


@router.post("/competitions/{competition_id}/verify", response_model=CompetitionCardOut)
async def admin_verify_competition(
    competition_id: str,
    request: Request,
    level: str = "officially_verified",
    actor: User = Depends(admin_or_reviewer),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    if level not in ("officially_verified", "source_confirmed", "needs_review", "archived"):
        raise AppError(code="INVALID_LEVEL", message="Invalid verification level.", status_code=400)
    comp = await db.get(Competition, competition_id)
    if not comp:
        raise AppError(code="NOT_FOUND", message="Competition not found.", status_code=404)

    now = datetime.now(timezone.utc)
    old_status = comp.verification_status
    comp.verification_status = level
    comp.last_verified_at = now
    if level in ("officially_verified", "source_confirmed"):
        comp.is_published = True

    db.add(
        CompetitionUpdate(
            competition_id=comp.id,
            change_type="verified",
            field_name="verification_status",
            old_value=old_status,
            new_value=level,
            summary=f"Verification status updated to {level} by reviewer.",
            detected_at=now,
        )
    )
    await record_audit(
        db,
        actor_user_id=actor.id,
        action="competition.verify",
        entity_type="competition",
        entity_id=comp.id,
        before={"verification_status": old_status},
        after={"verification_status": level},
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    await db.refresh(comp)
    return serialize_competition_card(comp)


@router.get("/review-queue")
async def get_review_queue(
    status: str = "pending",
    _actor: User = Depends(admin_or_reviewer),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(ReviewTask).where(ReviewTask.status == status).order_by(ReviewTask.created_at.desc()).limit(100)
        )
    ).scalars().all()
    return [
        {
            "id": r.id,
            "task_type": r.task_type,
            "status": r.status,
            "competition_id": r.competition_id,
            "submission_id": r.submission_id,
            "source_url": r.source_url,
            "raw_source_text": r.raw_source_text,
            "proposed_payload": r.proposed_payload,
            "evidence_map": r.evidence_map,
            "confidence": r.confidence,
            "reason": r.reason,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/review-tasks/{task_id}/decide")
async def decide_review_task(
    task_id: str,
    payload: ReviewDecisionIn,
    request: Request,
    actor: User = Depends(admin_or_reviewer),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    task = await db.get(ReviewTask, task_id)
    if not task:
        raise AppError(code="NOT_FOUND", message="Review task not found.", status_code=404)

    now = datetime.now(timezone.utc)
    task.reviewed_by_user_id = actor.id
    task.reviewed_at = now
    task.reviewer_notes = payload.reviewer_notes

    published_comp: Competition | None = None

    if payload.decision == "reject":
        task.status = "rejected"
        if task.submission_id:
            sub = await db.get(CommunitySubmission, task.submission_id)
            if sub:
                sub.status = "rejected"
    elif payload.decision == "needs_changes":
        task.status = "needs_changes"
    else:
        task.status = "approved"
        verif = payload.verification_level if payload.verification_level in ("officially_verified", "source_confirmed", "community_submitted") else "source_confirmed"

        if task.competition_id:
            comp = await db.get(Competition, task.competition_id)
            if comp:
                comp.is_published = True
                comp.verification_status = verif
                comp.last_verified_at = now
                published_comp = comp
        else:
            # Materialize competition from extracted payload + reviewer overrides
            prop = task.proposed_payload or {}
            ov = payload.overrides or {}

            def _val(key: str, default=None):
                if key in ov and ov[key] is not None:
                    return ov[key]
                raw = prop.get(key)
                if isinstance(raw, dict):
                    return raw.get("value", default)
                return raw if raw is not None else default

            title = str(_val("title") or "Untitled Competition").strip()
            org_name = str(_val("organiser") or "Community Organiser").strip()
            cat_slug = str(_val("category_slug") or "technology").strip()

            org_slug = slugify(org_name)
            org = (await db.execute(select(Organisation).where(Organisation.slug == org_slug))).scalar_one_or_none()
            if not org:
                org = Organisation(slug=org_slug, name=org_name, org_type="community", verification_status="unverified")
                db.add(org)
                await db.flush()

            cat = (await db.execute(select(Category).where(Category.slug == cat_slug))).scalar_one_or_none()
            if not cat:
                cat = (await db.execute(select(Category).where(Category.parent_id.is_(None)))).scalars().first()

            base_slug = slugify(title)
            slug = base_slug
            idx = 2
            while (await db.execute(select(Competition).where(Competition.slug == slug))).scalar_one_or_none():
                slug = f"{base_slug}-{idx}"
                idx += 1

            dl_raw = _val("registration_deadline")
            dl_dt = None
            if dl_raw:
                try:
                    dl_dt = datetime.fromisoformat(str(dl_raw).replace("Z", "+00:00"))
                except ValueError:
                    dl_dt = None
            dl_prec = str(ov.get("registration_deadline_precision") or prop.get("registration_deadline_precision") or ("day" if dl_dt else "unknown"))
            dl_dt = normalize_deadline(dl_dt, dl_prec)

            prize_raw = _val("prize_amount")
            prize_dec = Decimal(str(prize_raw)) if prize_raw is not None else None
            src_url = str(ov.get("official_source_url") or task.source_url or _val("registration_url") or "https://competex.lk")

            comp = Competition(
                slug=slug,
                title=title,
                normalized_title=normalize_title(title),
                short_description=str(ov.get("short_description") or prop.get("summary") or title)[:390],
                description=str(ov.get("description") or prop.get("summary") or task.raw_source_text or title),
                organiser_id=org.id,
                primary_category_id=cat.id,
                eligibility_summary=str(_val("eligibility") or "See official announcement for eligibility."),
                education_levels=ov.get("education_levels") or prop.get("education_levels") or [],
                format=str(_val("format") or "hybrid"),
                prize_amount=prize_dec,
                prize_currency=str(prop.get("prize_currency") or "LKR"),
                prize_summary=str(_val("prize_summary")) if _val("prize_summary") else None,
                registration_deadline=dl_dt,
                registration_deadline_precision=dl_prec,
                registration_url=str(_val("registration_url")) if _val("registration_url") else src_url,
                canonical_registration_url=canonicalize_url(str(_val("registration_url") or src_url)),
                official_source_url=src_url,
                banner_url=prop.get("banner_url"),
                verification_status=verif,
                is_published=True,
                last_verified_at=now,
            )
            db.add(comp)
            await db.flush()
            db.add(
                CompetitionSource(
                    competition_id=comp.id,
                    source_name=org.name,
                    source_url=src_url,
                    is_primary=True,
                    last_checked_at=now,
                )
            )
            for fname, ev_text in (task.evidence_map or {}).items():
                db.add(
                    FieldProvenance(
                        competition_id=comp.id,
                        field_name=fname,
                        field_value=str(_val(fname) or ev_text),
                        source_url=src_url,
                        evidence_text=str(ev_text),
                        confidence=task.confidence or 0.8,
                        extracted_at=now,
                    )
                )
            task.competition_id = comp.id
            published_comp = comp

        if task.submission_id:
            sub = await db.get(CommunitySubmission, task.submission_id)
            if sub:
                sub.status = "approved"
                if published_comp:
                    sub.published_competition_id = published_comp.id

    await record_audit(
        db,
        actor_user_id=actor.id,
        action=f"review_task.{payload.decision}",
        entity_type="review_task",
        entity_id=task.id,
        after={"status": task.status, "competition_id": published_comp.id if published_comp else task.competition_id},
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    return {
        "task_id": task.id,
        "status": task.status,
        "competition_id": published_comp.id if published_comp else task.competition_id,
        "competition_slug": published_comp.slug if published_comp else None,
    }


@router.get("/sources")
async def admin_list_sources(_actor: User = Depends(admin_or_reviewer), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(select(Source).where(Source.deleted_at.is_(None)).order_by(Source.status.asc(), Source.name.asc()))
    ).scalars().all()
    return [
        {
            "id": s.id,
            "external_id": s.external_id,
            "name": s.name,
            "org_type": s.org_type,
            "url": s.url,
            "supported_categories": s.supported_categories,
            "discovery_method": s.discovery_method,
            "robots_allows": s.robots_allows,
            "status": s.status,
            "reliability_rating": s.reliability_rating,
            "health_score": s.health_score,
            "consecutive_failures": s.consecutive_failures,
            "monitoring_frequency_hours": s.monitoring_frequency_hours,
            "last_checked_at": s.last_checked_at,
            "last_successful_at": s.last_successful_at,
            "is_enabled": s.is_enabled,
        }
        for s in rows
    ]


@router.post("/sources", status_code=201)
async def admin_create_source(
    payload: SourceWriteIn,
    request: Request,
    actor: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    try:
        safe_url = validate_public_url(payload.url, resolve_dns=False)
    except SSRFBlockedError as exc:
        raise AppError(code="SSRF_BLOCKED", message=str(exc), status_code=400) from exc

    src = Source(
        name=payload.name.strip(),
        org_type=payload.org_type,
        url=safe_url,
        supported_categories=payload.supported_categories,
        discovery_method=payload.discovery_method,
        monitoring_frequency_hours=payload.monitoring_frequency_hours,
        is_enabled=payload.is_enabled,
        status="unverified",
    )
    db.add(src)
    await db.flush()
    await record_audit(
        db,
        actor_user_id=actor.id,
        action="source.create",
        entity_type="source",
        entity_id=src.id,
        after={"name": src.name, "url": src.url},
    )
    await db.commit()
    return {"id": src.id, "name": src.name, "url": src.url, "status": src.status}


@router.put("/sources/{source_id}")
async def admin_update_source(
    source_id: str,
    payload: dict,
    request: Request,
    actor: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    src = await db.get(Source, source_id)
    if not src:
        raise AppError(code="NOT_FOUND", message="Source not found.", status_code=404)
    for k in ("name", "is_enabled", "monitoring_frequency_hours", "discovery_method", "status"):
        if k in payload:
            setattr(src, k, payload[k])
    await record_audit(db, actor_user_id=actor.id, action="source.update", entity_type="source", entity_id=src.id, after=payload)
    await db.commit()
    return {"id": src.id, "is_enabled": src.is_enabled, "status": src.status}


@router.post("/sources/{source_id}/run")
async def admin_run_source_now(
    source_id: str,
    request: Request,
    actor: User = Depends(admin_or_reviewer),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    src = await db.get(Source, source_id)
    if not src:
        raise AppError(code="NOT_FOUND", message="Source not found.", status_code=404)
    stats = await run_source_discovery(db, src)
    await record_audit(db, actor_user_id=actor.id, action="source.run", entity_type="source", entity_id=src.id, after=stats)
    await db.commit()
    return stats


@router.get("/dedupe/candidates")
async def admin_dedupe_candidates(_actor: User = Depends(admin_or_reviewer), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(select(DedupeDecision).order_by(DedupeDecision.created_at.desc()).limit(100))
    ).scalars().all()
    return [
        {
            "id": d.id,
            "primary_competition_id": d.primary_competition_id,
            "duplicate_competition_id": d.duplicate_competition_id,
            "candidate_title": d.candidate_title,
            "candidate_source_url": d.candidate_source_url,
            "similarity_score": d.similarity_score,
            "signals": d.signals_json,
            "decision": d.decision,
            "created_at": d.created_at,
        }
        for d in rows
    ]


@router.post("/dedupe/merge")
async def admin_dedupe_merge(
    payload: DedupeMergeIn,
    request: Request,
    actor: User = Depends(admin_or_reviewer),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    try:
        dec = await merge_competitions(
            db,
            primary_id=payload.primary_competition_id,
            duplicate_id=payload.duplicate_competition_id,
            actor_user_id=actor.id,
        )
    except ValueError as exc:
        raise AppError(code="MERGE_FAILED", message=str(exc), status_code=400) from exc
    await record_audit(
        db,
        actor_user_id=actor.id,
        action="dedupe.merge",
        entity_type="dedupe_decision",
        entity_id=dec.id,
        after={"primary": payload.primary_competition_id, "duplicate": payload.duplicate_competition_id},
    )
    await db.commit()
    return {"decision_id": dec.id, "decision": dec.decision}


@router.post("/dedupe/split")
async def admin_dedupe_split(
    payload: DedupeSplitIn,
    request: Request,
    actor: User = Depends(admin_or_reviewer),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    try:
        dec = await split_merged_decision(db, decision_id=payload.decision_id, actor_user_id=actor.id)
    except ValueError as exc:
        raise AppError(code="SPLIT_FAILED", message=str(exc), status_code=400) from exc
    await record_audit(
        db,
        actor_user_id=actor.id,
        action="dedupe.split",
        entity_type="dedupe_decision",
        entity_id=dec.id,
    )
    await db.commit()
    return {"decision_id": dec.id, "decision": dec.decision}


@router.get("/organisations")
async def admin_list_organisations(_actor: User = Depends(admin_or_reviewer), db: AsyncSession = Depends(get_db)):
    orgs = (await db.execute(select(Organisation).where(Organisation.deleted_at.is_(None)).order_by(Organisation.name.asc()))).scalars().all()
    verifs = (await db.execute(select(OrganisationVerification).where(OrganisationVerification.decision == "pending"))).scalars().all()
    verif_by_org = {v.organisation_id: v for v in verifs}
    return [
        {
            "id": o.id,
            "slug": o.slug,
            "name": o.name,
            "org_type": o.org_type,
            "website_url": o.website_url,
            "verification_status": o.verification_status,
            "is_suspended": o.is_suspended,
            "pending_evidence": (
                {"id": verif_by_org[o.id].id, "evidence_type": verif_by_org[o.id].evidence_type, "evidence_url": verif_by_org[o.id].evidence_url}
                if o.id in verif_by_org
                else None
            ),
        }
        for o in orgs
    ]


@router.post("/organisations/{org_id}/verify")
async def admin_verify_organisation(
    org_id: str,
    request: Request,
    actor: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    org = await db.get(Organisation, org_id)
    if not org:
        raise AppError(code="NOT_FOUND", message="Organisation not found.", status_code=404)
    now = datetime.now(timezone.utc)
    org.verification_status = "verified"
    org.verified_at = now
    pending_reqs = (
        await db.execute(
            select(OrganisationVerification).where(
                OrganisationVerification.organisation_id == org.id,
                OrganisationVerification.decision == "pending",
            )
        )
    ).scalars().all()
    for vr in pending_reqs:
        vr.decision = "approved"
        vr.reviewed_by_user_id = actor.id
        vr.reviewed_at = now
    await record_audit(db, actor_user_id=actor.id, action="organisation.verify", entity_type="organisation", entity_id=org.id)
    await db.commit()
    return {"id": org.id, "verification_status": org.verification_status}


@router.post("/organisations/{org_id}/suspend")
async def admin_suspend_organisation(
    org_id: str,
    request: Request,
    suspend: bool = True,
    actor: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    org = await db.get(Organisation, org_id)
    if not org:
        raise AppError(code="NOT_FOUND", message="Organisation not found.", status_code=404)
    org.is_suspended = suspend
    if suspend:
        org.verification_status = "suspended"
    await record_audit(
        db, actor_user_id=actor.id, action="organisation.suspend", entity_type="organisation", entity_id=org.id, after={"suspended": suspend}
    )
    await db.commit()
    return {"id": org.id, "is_suspended": org.is_suspended}


@router.get("/analytics")
async def admin_analytics(_actor: User = Depends(admin_or_reviewer), db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    comps = (await db.execute(select(Competition).where(Competition.deleted_at.is_(None)))).scalars().all()
    status_counts: Counter[str] = Counter()
    cat_counts: Counter[str] = Counter()
    verif_counts: Counter[str] = Counter()
    for c in comps:
        st = compute_competition_status(
            registration_start=c.registration_start,
            registration_deadline=c.registration_deadline,
            registration_deadline_precision=c.registration_deadline_precision,
            competition_start=c.competition_start,
            competition_end=c.competition_end,
            status_override=c.status_override,
            now=now,
        )
        status_counts[st.status] += 1
        cat_counts[c.primary_category.name if c.primary_category else "Other"] += 1
        verif_counts[c.verification_status] += 1

    sources = (await db.execute(select(Source).where(Source.deleted_at.is_(None)))).scalars().all()
    jobs = (await db.execute(select(DiscoveryJob).order_by(DiscoveryJob.created_at.desc()).limit(50))).scalars().all()
    succ_jobs = sum(1 for j in jobs if j.status == "succeeded")
    discovery_success_rate = round(succ_jobs / len(jobs), 3) if jobs else 1.0

    dedupe_total = (await db.execute(select(func.count(DedupeDecision.id)))).scalar_one()
    dedupe_merged = (
        await db.execute(select(func.count(DedupeDecision.id)).where(DedupeDecision.decision == "merged"))
    ).scalar_one()
    pending_reviews = (
        await db.execute(select(func.count(ReviewTask.id)).where(ReviewTask.status == "pending"))
    ).scalar_one()
    total_users = (await db.execute(select(func.count(User.id)).where(User.deleted_at.is_(None)))).scalar_one()
    total_saves = (await db.execute(select(func.count(SavedCompetition.id)))).scalar_one()

    top_viewed = sorted(comps, key=lambda c: -c.view_count)[:5]
    recent_logs = (
        await db.execute(select(SourceMonitoringLog).order_by(SourceMonitoringLog.created_at.desc()).limit(10))
    ).scalars().all()

    return {
        "generated_at": now,
        "totals": {
            "competitions": len(comps),
            "active_open": status_counts["open"] + status_counts["closing_soon"],
            "closing_soon": status_counts["closing_soon"],
            "expired": status_counts["closed"] + status_counts["completed"],
            "verified_sources": sum(1 for s in sources if s.status == "verified"),
            "total_sources": len(sources),
            "pending_reviews": int(pending_reviews),
            "users": int(total_users),
            "saves": int(total_saves),
        },
        "status_breakdown": [{"status": k, "count": v} for k, v in status_counts.items()],
        "category_breakdown": [{"category": k, "count": v} for k, v in cat_counts.most_common()],
        "verification_breakdown": [{"level": k, "count": v} for k, v in verif_counts.items()],
        "discovery": {
            "total_jobs": len(jobs),
            "success_rate": discovery_success_rate,
            "dedupe_candidates": int(dedupe_total),
            "dedupe_merged": int(dedupe_merged),
        },
        "most_viewed": [{"slug": c.slug, "title": c.title, "views": c.view_count} for c in top_viewed],
        "recent_jobs": [
            {
                "id": log.id,
                "source_id": log.source_id,
                "status": log.status,
                "http_status": log.http_status,
                "items_found": log.items_found,
                "duration_ms": log.duration_ms,
                "error_message": log.error_message,
                "created_at": log.created_at,
            }
            for log in recent_logs
        ],
    }


@router.get("/audit-logs")
async def admin_audit_logs(_actor: User = Depends(admin_or_reviewer), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100))).scalars().all()
    return [
        {
            "id": a.id,
            "actor_user_id": a.actor_user_id,
            "action": a.action,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "before": a.before_json,
            "after": a.after_json,
            "created_at": a.created_at,
        }
        for a in rows
    ]


@router.get("/evals/latest")
async def admin_latest_eval(_actor: User = Depends(admin_or_reviewer)):
    candidates = [
        Path(__file__).resolve().parents[5] / "evals" / "latest_report.json",
        Path("/workspace/evals/latest_report.json"),
        Path("evals/latest_report.json"),
    ]
    for p in candidates:
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    return {"status": "not_run", "message": "Run `python -m evals.runner` to generate an evaluation report."}
