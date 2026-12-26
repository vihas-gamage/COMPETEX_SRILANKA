from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_user_optional,
    require_user,
    serialize_competition_card,
    verify_csrf_if_cookie_auth,
)
from app.core.database import get_db
from app.core.errors import AppError
from app.core.rate_limit import enforce_rate_limit
from app.core.security import SSRFBlockedError, validate_public_url
from app.models import (
    Category,
    CommunitySubmission,
    Competition,
    CompetitionDocument,
    CompetitionSource,
    Organisation,
    OrganisationVerification,
    ReviewTask,
    User,
    UserRole,
)
from app.schemas.competitions import CompetitionCardOut, OrganisationSummaryOut
from app.schemas.portals import (
    CompetitionWriteIn,
    LinkSubmissionIn,
    OrganiserCreateIn,
    OrganiserVerificationRequestIn,
)
from app.services.status_engine import normalize_deadline
from app.services.text_utils import canonicalize_url, normalize_title, slugify
from app.services.upload_service import save_validated_document, save_validated_image
from workers.collectors.fetcher import RespectfulFetcher
from workers.collectors.parsers import normalize_html_to_text
from workers.extraction.extractor import extract_competition_from_text

router = APIRouter(tags=["Submissions & Organiser Portal"])


@router.post("/submissions/link", status_code=201)
async def submit_competition_link(
    payload: LinkSubmissionIn,
    request: Request,
    user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    enforce_rate_limit(request, "submit_link", limit=15)
    try:
        safe_url = validate_public_url(payload.source_url, resolve_dns=False)
    except SSRFBlockedError as exc:
        raise AppError(code="SSRF_BLOCKED", message=str(exc), status_code=400) from exc

    extracted_text = payload.announcement_text_hint or ""
    if not extracted_text:
        # Attempt respectful fetch (SSRF-guarded with DNS check); gracefully handle unreachable URLs
        try:
            fetcher = RespectfulFetcher(min_host_interval=0.0)
            fetched = await fetcher.fetch(safe_url, check_robots=True)
            if 200 <= fetched.status_code < 400 and fetched.body_text:
                _t, extracted_text = normalize_html_to_text(fetched.body_text)
        except SSRFBlockedError as exc:
            raise AppError(code="SSRF_BLOCKED", message=str(exc), status_code=400) from exc
        except Exception:
            extracted_text = f"Submitted competition link: {safe_url}\n{payload.notes or ''}"

    extraction = await extract_competition_from_text(extracted_text, source_url=safe_url)
    evidence_map = {
        fname: getattr(extraction, fname).evidence_text
        for fname in ("title", "organiser", "category_slug", "eligibility", "registration_deadline", "format", "prize_summary", "registration_url")
        if getattr(extraction, fname).evidence_text
    }

    sub = CommunitySubmission(
        submission_type="link",
        submitted_by_user_id=user.id if user else None,
        submitter_name=payload.submitter_name or (user.full_name if user else None),
        submitter_email=str(payload.submitter_email) if payload.submitter_email else (user.email if user else None),
        source_url=safe_url,
        extracted_text=extracted_text[:8000],
        notes=payload.notes,
        status="pending_review",
    )
    db.add(sub)
    await db.flush()

    task = ReviewTask(
        task_type="community_submission",
        status="pending",
        submission_id=sub.id,
        source_url=safe_url,
        raw_source_text=extracted_text[:8000],
        proposed_payload=extraction.model_dump(mode="json"),
        evidence_map=evidence_map,
        confidence=extraction.overall_confidence,
        reason="Community link submission awaiting human verification",
    )
    db.add(task)
    await db.flush()
    sub.review_task_id = task.id
    await db.commit()

    return {
        "submission_id": sub.id,
        "review_task_id": task.id,
        "status": sub.status,
        "extracted_preview": {
            "title": extraction.title.value,
            "organiser": extraction.organiser.value,
            "category_slug": extraction.category_slug.value,
            "registration_deadline": extraction.registration_deadline.value,
            "confidence": extraction.overall_confidence,
        },
    }


@router.post("/submissions/poster", status_code=201)
async def submit_competition_poster(
    request: Request,
    poster: UploadFile = File(...),
    poster_text: str = Form(default=""),
    source_url: str = Form(default=""),
    submitter_name: str = Form(default=""),
    notes: str = Form(default=""),
    user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """First-class Sri Lankan social poster submission -> image validation -> OCR/text extraction -> Review Queue."""
    enforce_rate_limit(request, "submit_poster", limit=15)
    if source_url.strip():
        try:
            source_url = validate_public_url(source_url, resolve_dns=False)
        except SSRFBlockedError as exc:
            raise AppError(code="SSRF_BLOCKED", message=str(exc), status_code=400) from exc

    rel_url, _mime, _size = await save_validated_image(poster, subdir="posters")
    combined_text = "\n".join(filter(None, [poster_text.strip(), notes.strip(), source_url.strip()]))
    if not combined_text:
        combined_text = f"Uploaded competition poster image ({rel_url}). Manual transcription required."

    extraction = await extract_competition_from_text(combined_text, source_url=source_url or rel_url)
    evidence_map = {
        fname: getattr(extraction, fname).evidence_text
        for fname in ("title", "organiser", "category_slug", "eligibility", "registration_deadline", "format", "prize_summary", "registration_url")
        if getattr(extraction, fname).evidence_text
    }

    sub = CommunitySubmission(
        submission_type="poster",
        submitted_by_user_id=user.id if user else None,
        submitter_name=submitter_name.strip() or (user.full_name if user else None),
        submitter_email=user.email if user else None,
        source_url=source_url or None,
        poster_file_path=rel_url,
        extracted_text=combined_text[:8000],
        notes=notes.strip() or None,
        status="pending_review",
    )
    db.add(sub)
    await db.flush()

    proposed = extraction.model_dump(mode="json")
    proposed["banner_url"] = rel_url
    task = ReviewTask(
        task_type="community_submission",
        status="pending",
        submission_id=sub.id,
        source_url=source_url or rel_url,
        raw_source_text=combined_text[:8000],
        proposed_payload=proposed,
        evidence_map=evidence_map,
        confidence=extraction.overall_confidence,
        reason="Community poster submission awaiting OCR review & human verification",
    )
    db.add(task)
    await db.flush()
    sub.review_task_id = task.id
    await db.commit()

    return {
        "submission_id": sub.id,
        "review_task_id": task.id,
        "poster_url": rel_url,
        "status": sub.status,
        "extracted_preview": {
            "title": extraction.title.value,
            "organiser": extraction.organiser.value,
            "category_slug": extraction.category_slug.value,
            "registration_deadline": extraction.registration_deadline.value,
            "confidence": extraction.overall_confidence,
        },
    }


@router.get("/organiser/organisations", response_model=list[OrganisationSummaryOut])
async def my_organisations(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(Organisation).where(
                Organisation.owner_user_id == user.id,
                Organisation.deleted_at.is_(None),
            )
        )
    ).scalars().all()
    return [OrganisationSummaryOut.model_validate(o) for o in rows]


@router.post("/organiser/organisations", response_model=OrganisationSummaryOut, status_code=201)
async def create_organiser_profile(
    payload: OrganiserCreateIn,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create an organisation profile.
    CRITICAL (§10 / §13): Creating an account NEVER grants a verified badge;
    verification_status is strictly 'unverified' until an admin approves verification evidence.
    """
    verify_csrf_if_cookie_auth(request)
    if payload.website_url:
        try:
            validate_public_url(payload.website_url, resolve_dns=False)
        except SSRFBlockedError as exc:
            raise AppError(code="SSRF_BLOCKED", message=str(exc), status_code=400) from exc

    base_slug = slugify(payload.name)
    slug = base_slug
    idx = 2
    while (await db.execute(select(Organisation).where(Organisation.slug == slug))).scalar_one_or_none():
        slug = f"{base_slug}-{idx}"
        idx += 1

    org = Organisation(
        slug=slug,
        name=payload.name.strip(),
        org_type=payload.org_type,
        description=payload.description,
        website_url=payload.website_url,
        official_email_domain=payload.official_email_domain,
        province_code=payload.province_code,
        district_code=payload.district_code,
        owner_user_id=user.id,
        verification_status="unverified",
    )
    db.add(org)
    if "organiser" not in user.role_names:
        db.add(UserRole(user_id=user.id, role="organiser"))
    await db.commit()
    await db.refresh(org)
    return OrganisationSummaryOut.model_validate(org)


@router.post("/organiser/verification-request", status_code=201)
async def request_organisation_verification(
    payload: OrganiserVerificationRequestIn,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    org = await db.get(Organisation, payload.organisation_id)
    if not org or org.owner_user_id != user.id:
        raise AppError(code="FORBIDDEN", message="You do not own this organisation.", status_code=403)
    if org.is_suspended:
        raise AppError(code="ORG_SUSPENDED", message="Suspended organisations cannot request verification.", status_code=403)

    verif = OrganisationVerification(
        organisation_id=org.id,
        requested_by_user_id=user.id,
        evidence_type=payload.evidence_type,
        evidence_url=payload.evidence_url,
        evidence_notes=payload.evidence_notes,
        decision="pending",
    )
    org.verification_status = "pending"
    db.add(verif)
    await db.commit()
    return {"verification_request_id": verif.id, "organisation_status": org.verification_status}


@router.get("/organiser/competitions", response_model=list[CompetitionCardOut])
async def list_my_organiser_competitions(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    org_ids = (
        await db.execute(select(Organisation.id).where(Organisation.owner_user_id == user.id))
    ).scalars().all()
    if not org_ids:
        return []
    comps = (
        await db.execute(
            select(Competition)
            .where(Competition.organiser_id.in_(org_ids), Competition.deleted_at.is_(None))
            .order_by(Competition.created_at.desc())
        )
    ).scalars().all()
    return [serialize_competition_card(c) for c in comps]


@router.post("/organiser/competitions", response_model=CompetitionCardOut, status_code=201)
async def submit_organiser_competition(
    payload: CompetitionWriteIn,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    org = await db.get(Organisation, payload.organiser_id)
    if not org or (org.owner_user_id != user.id and "admin" not in user.role_names):
        raise AppError(code="FORBIDDEN", message="You do not manage this organisation.", status_code=403)
    if org.is_suspended:
        raise AppError(code="ORG_SUSPENDED", message="Suspended organisations cannot submit competitions.", status_code=403)

    cat = (await db.execute(select(Category).where(Category.slug == payload.primary_category_slug))).scalar_one_or_none()
    if not cat:
        raise AppError(code="INVALID_CATEGORY", message=f"Unknown category '{payload.primary_category_slug}'.", status_code=400)
    subcat = None
    if payload.subcategory_slug:
        subcat = (await db.execute(select(Category).where(Category.slug == payload.subcategory_slug))).scalar_one_or_none()

    # Non-negotiable: unverified organisation NEVER receives 'officially_verified' badge!
    is_org_verified = org.verification_status == "verified"
    verif_status = "officially_verified" if is_org_verified else "community_submitted"

    base_slug = slugify(payload.title)
    slug = base_slug
    idx = 2
    while (await db.execute(select(Competition).where(Competition.slug == slug))).scalar_one_or_none():
        slug = f"{base_slug}-{idx}"
        idx += 1

    norm_deadline = normalize_deadline(payload.registration_deadline, payload.registration_deadline_precision)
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
        registration_deadline=norm_deadline,
        registration_deadline_precision=payload.registration_deadline_precision,
        competition_start=payload.competition_start,
        competition_start_precision=payload.competition_start_precision,
        competition_end=payload.competition_end,
        competition_end_precision=payload.competition_end_precision,
        registration_url=payload.registration_url,
        canonical_registration_url=canonicalize_url(payload.registration_url),
        official_source_url=payload.official_source_url,
        verification_status=verif_status,
        featured=False,
        is_published=is_org_verified,
        last_verified_at=datetime.now(timezone.utc) if is_org_verified else None,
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
    if not is_org_verified:
        db.add(
            ReviewTask(
                task_type="organiser_submission",
                status="pending",
                competition_id=comp.id,
                source_url=payload.official_source_url,
                raw_source_text=payload.description[:6000],
                proposed_payload={"title": comp.title, "organiser": org.name},
                confidence=0.85,
                reason=f"Submitted by unverified organisation '{org.name}' — admin review required before publishing.",
            )
        )
    await db.commit()
    await db.refresh(comp)
    return serialize_competition_card(comp)


@router.post("/organiser/competitions/{competition_id}/banner")
async def upload_competition_banner(
    competition_id: str,
    banner: UploadFile = File(...),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    comp = await db.get(Competition, competition_id)
    if not comp:
        raise AppError(code="NOT_FOUND", message="Competition not found.", status_code=404)
    if comp.organiser.owner_user_id != user.id and "admin" not in user.role_names:
        raise AppError(code="FORBIDDEN", message="Not authorized to edit this competition.", status_code=403)
    rel_url, _mime, _size = await save_validated_image(banner, subdir="banners")
    comp.banner_url = rel_url
    await db.commit()
    return {"banner_url": rel_url}


@router.post("/organiser/competitions/{competition_id}/documents")
async def upload_competition_document(
    competition_id: str,
    title: str = Form(...),
    document: UploadFile = File(...),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    comp = await db.get(Competition, competition_id)
    if not comp:
        raise AppError(code="NOT_FOUND", message="Competition not found.", status_code=404)
    if comp.organiser.owner_user_id != user.id and "admin" not in user.role_names:
        raise AppError(code="FORBIDDEN", message="Not authorized to edit this competition.", status_code=403)
    rel_url, mime, size = await save_validated_document(document, subdir="docs")
    doc = CompetitionDocument(
        competition_id=comp.id,
        title=title.strip()[:200],
        file_url=rel_url,
        mime_type=mime,
        file_size_bytes=size,
    )
    db.add(doc)
    await db.commit()
    return {"id": doc.id, "file_url": rel_url, "size_bytes": size}
