from datetime import datetime, timezone

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import verify_session_token
from app.models.competitions import Competition
from app.models.users import User
from app.schemas.competitions import (
    CompetitionCardOut,
    CompetitionDetailOut,
    CompetitionDocumentOut,
    CompetitionSourceOut,
    CompetitionUpdateOut,
    FieldProvenanceOut,
    OrganisationSummaryOut,
)
from app.services.status_engine import compute_competition_status


async def get_current_user_optional(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User | None:
    settings = get_settings()
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
    if not token:
        return None

    user_id = verify_session_token(token)
    if not user_id:
        return None

    user = (
        await db.execute(select(User).where(User.id == user_id, User.deleted_at.is_(None), User.is_active.is_(True)))
    ).scalar_one_or_none()
    return user


async def require_user(user: User | None = Depends(get_current_user_optional)) -> User:
    if not user:
        raise AppError(code="UNAUTHORIZED", message="Authentication required.", status_code=401)
    return user


def require_roles(*allowed_roles: str):
    async def _checker(user: User = Depends(require_user)) -> User:
        user_roles = set(user.role_names)
        if not user_roles.intersection(allowed_roles):
            raise AppError(
                code="FORBIDDEN",
                message=f"Requires one of roles: {', '.join(allowed_roles)}.",
                status_code=403,
            )
        return user

    return _checker


def verify_csrf_if_cookie_auth(request: Request) -> None:
    """Enforce double-submit CSRF protection when authenticated via session cookie on state-changing requests."""
    settings = get_settings()
    has_cookie = settings.session_cookie_name in request.cookies
    has_bearer = request.headers.get("Authorization", "").startswith("Bearer ")
    if has_cookie and not has_bearer and request.method in ("POST", "PUT", "PATCH", "DELETE"):
        csrf_cookie = request.cookies.get(settings.csrf_cookie_name)
        csrf_header = request.headers.get("X-CSRF-Token")
        if csrf_cookie and csrf_header and csrf_cookie != csrf_header:
            raise AppError(code="CSRF_INVALID", message="Invalid CSRF token.", status_code=403)


def fixture_filter_clause():
    settings = get_settings()
    if not settings.fixtures_allowed:
        return Competition.is_fixture.is_(False)
    return True


def serialize_competition_card(
    comp: Competition,
    *,
    saved_ids: set[str] | None = None,
    recommendation_reason: str | None = None,
    now: datetime | None = None,
) -> CompetitionCardOut:
    st = compute_competition_status(
        registration_start=comp.registration_start,
        registration_deadline=comp.registration_deadline,
        registration_deadline_precision=comp.registration_deadline_precision,
        competition_start=comp.competition_start,
        competition_end=comp.competition_end,
        status_override=comp.status_override,
        now=now or datetime.now(timezone.utc),
    )
    org = comp.organiser
    pcat = comp.primary_category
    scat = comp.subcategory
    return CompetitionCardOut(
        id=comp.id,
        slug=comp.slug,
        title=comp.title,
        short_description=comp.short_description,
        organiser=OrganisationSummaryOut(
            id=org.id,
            slug=org.slug,
            name=org.name,
            org_type=org.org_type,
            website_url=org.website_url,
            logo_url=org.logo_url,
            verification_status=org.verification_status,
            province_code=org.province_code,
            district_code=org.district_code,
        ),
        category_slug=pcat.slug,
        category_name=pcat.name,
        category_color=pcat.color_token,
        category_icon=pcat.icon,
        subcategory_slug=scat.slug if scat else None,
        subcategory_name=scat.name if scat else None,
        eligibility_summary=comp.eligibility_summary,
        education_levels=comp.education_levels or [],
        al_streams=comp.al_streams or [],
        format=comp.format,
        scope=comp.scope,
        location_text=comp.location_text,
        province_code=comp.province_code,
        district_code=comp.district_code,
        is_free=comp.is_free,
        registration_fee=comp.registration_fee,
        fee_currency=comp.fee_currency,
        prize_amount=comp.prize_amount,
        prize_currency=comp.prize_currency,
        prize_summary=comp.prize_summary,
        registration_start=comp.registration_start,
        registration_deadline=comp.registration_deadline,
        registration_deadline_precision=comp.registration_deadline_precision,
        competition_start=comp.competition_start,
        competition_end=comp.competition_end,
        computed_status=st.status,
        is_registration_open=st.is_registration_open,
        urgency=st.urgency,
        seconds_remaining=st.seconds_remaining,
        deadline_display=st.deadline_display,
        verification_status=comp.verification_status,
        featured=comp.featured,
        banner_url=comp.banner_url,
        registration_url=comp.registration_url,
        official_source_url=comp.official_source_url,
        last_verified_at=comp.last_verified_at,
        created_at=comp.created_at,
        is_saved=(comp.id in saved_ids) if saved_ids else False,
        recommendation_reason=recommendation_reason,
    )


def serialize_competition_detail(
    comp: Competition,
    *,
    provenance_rows: list,
    update_rows: list,
    related_cards: list[CompetitionCardOut],
    saved_ids: set[str] | None = None,
    now: datetime | None = None,
) -> CompetitionDetailOut:
    card = serialize_competition_card(comp, saved_ids=saved_ids, now=now)
    return CompetitionDetailOut(
        **card.model_dump(),
        description=comp.description,
        rules_summary=comp.rules_summary,
        min_age=comp.min_age,
        max_age=comp.max_age,
        participation_type=comp.participation_type,
        team_min=comp.team_min,
        team_max=comp.team_max,
        institution_restriction=comp.institution_restriction,
        nationality_restriction=comp.nationality_restriction,
        eligibility_notes=comp.eligibility_notes,
        registration_start_precision=comp.registration_start_precision,
        competition_start_precision=comp.competition_start_precision,
        competition_end_precision=comp.competition_end_precision,
        announcement_published_at=comp.announcement_published_at,
        contact_email=comp.contact_email,
        view_count=comp.view_count,
        documents=[CompetitionDocumentOut.model_validate(d) for d in (comp.documents or [])],
        sources=[CompetitionSourceOut.model_validate(s) for s in (comp.sources or [])],
        provenance=[FieldProvenanceOut.model_validate(p) for p in provenance_rows],
        updates=[CompetitionUpdateOut.model_validate(u) for u in update_rows],
        related=related_cards,
    )
