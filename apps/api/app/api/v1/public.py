import base64
import hashlib
import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_user_optional,
    serialize_competition_card,
    serialize_competition_detail,
)
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.rate_limit import enforce_rate_limit
from app.models import (
    Category,
    Competition,
    CompetitionUpdate,
    District,
    FieldProvenance,
    NewsletterSubscription,
    Organisation,
    Province,
    SavedCompetition,
    Source,
    User,
)
from app.schemas.competitions import (
    CategoryOut,
    CompetitionCardOut,
    CompetitionDetailOut,
    CompetitionSourceOut,
    CompetitionSourcesBundleOut,
    CompetitionUpdateOut,
    DistrictOut,
    EligibilityCheckIn,
    EligibilityCheckOut,
    FieldProvenanceOut,
    NewsletterSubscribeIn,
    OrganisationDetailOut,
    OrganisationSummaryOut,
    PaginatedCompetitionsOut,
    ProvinceOut,
    SearchSuggestionItem,
    SearchSuggestOut,
    StatsOut,
)
from app.services.eligibility_service import evaluate_eligibility
from app.services.ics_service import build_competition_ics
from app.services.status_engine import compute_competition_status
from workers.dedupe.deduplicator import trigram_similarity

router = APIRouter(tags=["Public Discovery"])


async def _load_visible_competitions(db: AsyncSession) -> list[Competition]:
    settings = get_settings()
    stmt = select(Competition).where(
        Competition.deleted_at.is_(None),
        Competition.is_published.is_(True),
    )
    if not settings.fixtures_allowed:
        stmt = stmt.where(Competition.is_fixture.is_(False))
    return list((await db.execute(stmt)).scalars().all())


async def _get_saved_ids(db: AsyncSession, user: User | None) -> set[str]:
    if not user:
        return set()
    rows = (
        await db.execute(select(SavedCompetition.competition_id).where(SavedCompetition.user_id == user.id))
    ).scalars().all()
    return set(rows)


def _matches_query(comp: Competition, q: str) -> float:
    ql = q.strip().lower()
    if not ql:
        return 1.0
    haystack = " ".join(
        filter(
            None,
            [
                comp.title,
                comp.short_description,
                comp.eligibility_summary,
                comp.organiser.name if comp.organiser else "",
                comp.primary_category.name if comp.primary_category else "",
                comp.subcategory.name if comp.subcategory else "",
                comp.location_text or "",
                comp.search_keywords or "",
            ],
        )
    ).lower()
    if ql in haystack:
        return 1.0
    tokens = [t for t in ql.split() if len(t) >= 2]
    if tokens and all(t in haystack for t in tokens):
        return 0.9
    # Typo-tolerant fallback via character trigrams
    sim = max(
        trigram_similarity(ql, comp.title),
        trigram_similarity(ql, comp.organiser.name if comp.organiser else ""),
    )
    return sim if sim >= 0.28 else 0.0


def _set_etag(response: Response, payload_str: str) -> None:
    etag = f'W/"{hashlib.sha1(payload_str.encode("utf-8")).hexdigest()[:16]}"'
    response.headers["ETag"] = etag
    response.headers["Cache-Control"] = "public, max-age=30"


@router.get("/stats", response_model=StatsOut)
async def get_stats(db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    comps = await _load_visible_competitions(db)
    open_now = 0
    closing_soon = 0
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
        if st.is_registration_open:
            open_now += 1
        if st.status == "closing_soon":
            closing_soon += 1

    verified_orgs = (
        await db.execute(
            select(func.count(Organisation.id)).where(
                Organisation.deleted_at.is_(None),
                Organisation.verification_status == "verified",
            )
        )
    ).scalar_one()
    verified_sources = (
        await db.execute(
            select(func.count(Source.id)).where(
                Source.deleted_at.is_(None),
                Source.status == "verified",
            )
        )
    ).scalar_one()

    return StatsOut(
        total_published=len(comps),
        open_now=open_now,
        closing_soon=closing_soon,
        verified_organisers=int(verified_orgs),
        verified_sources=int(verified_sources),
        updated_at=now,
    )


@router.get("/competitions", response_model=PaginatedCompetitionsOut)
async def list_competitions(
    request: Request,
    response: Response,
    q: str | None = None,
    category: str | None = None,
    subcategory: str | None = None,
    education_level: str | None = None,
    al_stream: str | None = None,
    province: str | None = None,
    district: str | None = None,
    format: str | None = None,
    fee_type: str | None = None,  # free | paid
    has_prize: bool | None = None,
    status: str | None = None,  # open | closing_soon | upcoming | closed | all
    closing_soon: bool | None = None,
    newly_announced: bool | None = None,
    organiser_id: str | None = None,
    verification_status: str | None = None,
    sort: str = Query(default="recommended"),
    cursor: str | None = None,
    limit: int = Query(default=24, ge=1, le=100),
    user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    enforce_rate_limit(request, "public_list", limit=120)
    now = datetime.now(timezone.utc)
    comps = await _load_visible_competitions(db)
    saved_ids = await _get_saved_ids(db, user)

    cards_with_score: list[tuple[CompetitionCardOut, float]] = []
    for c in comps:
        q_score = _matches_query(c, q) if q else 1.0
        if q and q_score <= 0:
            continue
        card = serialize_competition_card(c, saved_ids=saved_ids, now=now)
        cards_with_score.append((card, q_score))

    # Compute facets on search-matched open/all base before narrow facet filters
    facets: dict[str, dict[str, int]] = {
        "category": dict(Counter(card.category_slug for card, _ in cards_with_score)),
        "format": dict(Counter(card.format for card, _ in cards_with_score)),
        "status": dict(Counter(card.computed_status for card, _ in cards_with_score)),
        "province": dict(Counter(card.province_code for card, _ in cards_with_score if card.province_code)),
        "education_level": dict(
            Counter(lvl for card, _ in cards_with_score for lvl in card.education_levels)
        ),
    }

    filtered: list[tuple[CompetitionCardOut, float]] = []
    for card, score in cards_with_score:
        if category and card.category_slug != category:
            continue
        if subcategory and card.subcategory_slug != subcategory:
            continue
        if education_level:
            lvls = set(card.education_levels)
            if education_level != "open" and education_level not in lvls and "open" not in lvls:
                continue
        if al_stream and al_stream.lower() not in {s.lower() for s in card.al_streams}:
            continue
        if province and card.province_code != province:
            continue
        if district and card.district_code != district:
            continue
        if format and card.format != format:
            continue
        if fee_type == "free" and card.is_free is not True and (card.registration_fee or 0) > 0:
            continue
        if fee_type == "paid" and not (card.is_free is False or (card.registration_fee or 0) > 0):
            continue
        if has_prize is True and not (card.prize_amount or (card.prize_summary and "not announced" not in card.prize_summary.lower())):
            continue
        if closing_soon is True and card.computed_status != "closing_soon":
            continue
        if newly_announced is True and (now - card.created_at) > timedelta(days=14):
            continue
        if organiser_id and card.organiser.id != organiser_id and card.organiser.slug != organiser_id:
            continue
        if verification_status and card.verification_status != verification_status:
            continue

        # Status filter — CRITICAL: expired registrations NEVER pass 'open' or 'closing_soon'
        if status == "open":
            if not card.is_registration_open:
                continue
        elif status == "closing_soon":
            if card.computed_status != "closing_soon" or not card.is_registration_open:
                continue
        elif status == "upcoming":
            if card.computed_status != "upcoming":
                continue
        elif status == "closed":
            if card.is_registration_open:
                continue
        elif status and status != "all":
            if card.computed_status != status:
                continue

        filtered.append((card, score))

    # Sorting
    if sort == "deadline":
        filtered.sort(
            key=lambda pair: (
                0 if pair[0].is_registration_open else 1,
                pair[0].seconds_remaining if pair[0].seconds_remaining is not None else 10**12,
                pair[0].title.lower(),
            )
        )
    elif sort == "newest":
        filtered.sort(key=lambda pair: pair[0].created_at, reverse=True)
    elif sort == "recently_updated":
        filtered.sort(
            key=lambda pair: pair[0].last_verified_at or pair[0].created_at,
            reverse=True,
        )
    elif sort == "prize":
        filtered.sort(
            key=lambda pair: float(pair[0].prize_amount) if pair[0].prize_amount is not None else -1.0,
            reverse=True,
        )
    elif sort == "alphabetical":
        filtered.sort(key=lambda pair: pair[0].title.lower())
    else:
        # Recommended default: open first, featured + search relevance + closing soonest
        filtered.sort(
            key=lambda pair: (
                0 if pair[0].is_registration_open else 1,
                -pair[1],
                0 if pair[0].featured else 1,
                pair[0].seconds_remaining if pair[0].seconds_remaining is not None else 10**12,
            )
        )

    offset = 0
    if cursor:
        try:
            offset = max(0, int(base64.urlsafe_b64decode(cursor.encode()).decode()))
        except Exception:
            offset = 0

    total = len(filtered)
    page_items = [pair[0] for pair in filtered[offset : offset + limit]]
    next_cursor = None
    if offset + limit < total:
        next_cursor = base64.urlsafe_b64encode(str(offset + limit).encode()).decode()

    result = PaginatedCompetitionsOut(
        items=page_items,
        next_cursor=next_cursor,
        total_count=total,
        facets=facets,
    )
    _set_etag(response, f"{total}:{offset}:{','.join(i.id for i in page_items)}")
    return result


@router.get("/competitions/featured", response_model=list[CompetitionCardOut])
async def featured_competitions(
    user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    comps = await _load_visible_competitions(db)
    saved_ids = await _get_saved_ids(db, user)
    items = []
    for c in comps:
        if not c.featured:
            continue
        card = serialize_competition_card(c, saved_ids=saved_ids, now=now)
        # Non-negotiable §2.6: Expired competitions NEVER appear in Featured-as-open!
        if card.is_registration_open:
            items.append(card)
    items.sort(key=lambda x: x.seconds_remaining if x.seconds_remaining is not None else 10**12)
    return items[:8]


@router.get("/competitions/closing-soon", response_model=list[CompetitionCardOut])
async def closing_soon_competitions(
    user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    comps = await _load_visible_competitions(db)
    saved_ids = await _get_saved_ids(db, user)
    items = []
    for c in comps:
        card = serialize_competition_card(c, saved_ids=saved_ids, now=now)
        if card.is_registration_open and card.computed_status == "closing_soon":
            items.append(card)
    items.sort(key=lambda x: x.seconds_remaining if x.seconds_remaining is not None else 10**12)
    return items


@router.get("/competitions/recent", response_model=list[CompetitionCardOut])
async def recent_competitions(
    user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    comps = await _load_visible_competitions(db)
    saved_ids = await _get_saved_ids(db, user)
    items = [serialize_competition_card(c, saved_ids=saved_ids, now=now) for c in comps]
    items.sort(key=lambda x: (0 if x.is_registration_open else 1, -x.created_at.timestamp()))
    return items[:10]


@router.get("/competitions/{slug}", response_model=CompetitionDetailOut)
async def get_competition_detail(
    slug: str,
    user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    stmt = select(Competition).where(
        Competition.slug == slug,
        Competition.deleted_at.is_(None),
        Competition.is_published.is_(True),
    )
    if not settings.fixtures_allowed:
        stmt = stmt.where(Competition.is_fixture.is_(False))

    comp = (await db.execute(stmt)).scalar_one_or_none()
    if not comp:
        raise AppError(code="NOT_FOUND", message=f"Competition '{slug}' not found.", status_code=404)

    comp.view_count += 1
    await db.commit()

    prov_rows = (
        await db.execute(
            select(FieldProvenance)
            .where(FieldProvenance.competition_id == comp.id)
            .order_by(FieldProvenance.extracted_at.desc())
        )
    ).scalars().all()
    upd_rows = (
        await db.execute(
            select(CompetitionUpdate)
            .where(CompetitionUpdate.competition_id == comp.id)
            .order_by(CompetitionUpdate.detected_at.desc())
        )
    ).scalars().all()

    now = datetime.now(timezone.utc)
    saved_ids = await _get_saved_ids(db, user)

    all_visible = await _load_visible_competitions(db)
    related_cards = [
        serialize_competition_card(other, saved_ids=saved_ids, now=now)
        for other in all_visible
        if other.id != comp.id and other.primary_category_id == comp.primary_category_id
    ]
    related_cards.sort(key=lambda x: (0 if x.is_registration_open else 1, x.title))

    return serialize_competition_detail(
        comp,
        provenance_rows=list(prov_rows),
        update_rows=list(upd_rows),
        related_cards=related_cards[:4],
        saved_ids=saved_ids,
        now=now,
    )


@router.get("/competitions/{slug}/sources", response_model=CompetitionSourcesBundleOut)
async def get_competition_sources(slug: str, db: AsyncSession = Depends(get_db)):
    comp = (
        await db.execute(select(Competition).where(Competition.slug == slug, Competition.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if not comp:
        raise AppError(code="NOT_FOUND", message="Competition not found.", status_code=404)
    prov_rows = (
        await db.execute(select(FieldProvenance).where(FieldProvenance.competition_id == comp.id))
    ).scalars().all()
    upd_rows = (
        await db.execute(
            select(CompetitionUpdate)
            .where(CompetitionUpdate.competition_id == comp.id)
            .order_by(CompetitionUpdate.detected_at.desc())
        )
    ).scalars().all()
    return CompetitionSourcesBundleOut(
        competition_id=comp.id,
        slug=comp.slug,
        verification_status=comp.verification_status,
        last_verified_at=comp.last_verified_at,
        sources=[CompetitionSourceOut.model_validate(s) for s in comp.sources],
        provenance=[FieldProvenanceOut.model_validate(p) for p in prov_rows],
        updates=[CompetitionUpdateOut.model_validate(u) for u in upd_rows],
    )


@router.get("/competitions/{slug}/ics")
async def get_competition_ics(slug: str, db: AsyncSession = Depends(get_db)):
    comp = (
        await db.execute(select(Competition).where(Competition.slug == slug, Competition.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if not comp:
        raise AppError(code="NOT_FOUND", message="Competition not found.", status_code=404)
    ics_text = build_competition_ics(comp, get_settings().app_url)
    return PlainTextResponse(
        content=ics_text,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{comp.slug}.ics"'},
    )


@router.get("/categories", response_model=list[CategoryOut])
async def list_categories(db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    comps = await _load_visible_competitions(db)
    open_cat_counts: Counter[str] = Counter()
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
        if st.is_registration_open:
            open_cat_counts[c.primary_category_id] += 1
            if c.subcategory_id:
                open_cat_counts[c.subcategory_id] += 1

    all_cats = (await db.execute(select(Category).order_by(Category.sort_order.asc(), Category.name.asc()))).scalars().all()
    by_parent: dict[str | None, list[Category]] = {}
    for c in all_cats:
        by_parent.setdefault(c.parent_id, []).append(c)

    out: list[CategoryOut] = []
    for top in by_parent.get(None, []):
        subs = [
            CategoryOut(
                id=s.id,
                slug=s.slug,
                name=s.name,
                name_si=s.name_si,
                name_ta=s.name_ta,
                description=s.description,
                icon=s.icon,
                color_token=s.color_token,
                parent_id=s.parent_id,
                open_count=open_cat_counts[s.id],
            )
            for s in by_parent.get(top.id, [])
        ]
        out.append(
            CategoryOut(
                id=top.id,
                slug=top.slug,
                name=top.name,
                name_si=top.name_si,
                name_ta=top.name_ta,
                description=top.description,
                icon=top.icon,
                color_token=top.color_token,
                parent_id=None,
                open_count=open_cat_counts[top.id],
                subcategories=subs,
            )
        )
    return out


@router.get("/organisations", response_model=list[OrganisationSummaryOut])
async def list_organisations(db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    comps = await _load_visible_competitions(db)
    open_by_org: Counter[str] = Counter()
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
        if st.is_registration_open:
            open_by_org[c.organiser_id] += 1

    orgs = (
        await db.execute(
            select(Organisation)
            .where(Organisation.deleted_at.is_(None), Organisation.is_suspended.is_(False))
            .order_by(Organisation.name.asc())
        )
    ).scalars().all()
    return [
        OrganisationSummaryOut(
            id=o.id,
            slug=o.slug,
            name=o.name,
            org_type=o.org_type,
            website_url=o.website_url,
            logo_url=o.logo_url,
            verification_status=o.verification_status,
            province_code=o.province_code,
            district_code=o.district_code,
            open_competitions_count=open_by_org[o.id],
        )
        for o in orgs
    ]


@router.get("/organisations/{org_id_or_slug}", response_model=OrganisationDetailOut)
async def get_organisation(org_id_or_slug: str, db: AsyncSession = Depends(get_db)):
    org = (
        await db.execute(
            select(Organisation).where(
                Organisation.deleted_at.is_(None),
                (Organisation.id == org_id_or_slug) | (Organisation.slug == org_id_or_slug),
            )
        )
    ).scalar_one_or_none()
    if not org:
        raise AppError(code="NOT_FOUND", message="Organisation not found.", status_code=404)
    now = datetime.now(timezone.utc)
    comps = [c for c in await _load_visible_competitions(db) if c.organiser_id == org.id]
    cards = [serialize_competition_card(c, now=now) for c in comps]
    open_cnt = sum(1 for c in cards if c.is_registration_open)
    return OrganisationDetailOut(
        id=org.id,
        slug=org.slug,
        name=org.name,
        org_type=org.org_type,
        description=org.description,
        website_url=org.website_url,
        official_email_domain=org.official_email_domain,
        logo_url=org.logo_url,
        verification_status=org.verification_status,
        province_code=org.province_code,
        district_code=org.district_code,
        verified_at=org.verified_at,
        open_competitions_count=open_cnt,
        competitions=cards,
    )


@router.get("/geo/provinces", response_model=list[ProvinceOut])
async def list_provinces(db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    comps = await _load_visible_competitions(db)
    counts: Counter[str] = Counter()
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
        if st.is_registration_open and c.province_code:
            counts[c.province_code] += 1
    provs = (await db.execute(select(Province).order_by(Province.code.asc()))).scalars().all()
    return [
        ProvinceOut(
            code=p.code,
            name_en=p.name_en,
            name_si=p.name_si,
            name_ta=p.name_ta,
            open_count=counts[p.code],
        )
        for p in provs
    ]


@router.get("/geo/districts", response_model=list[DistrictOut])
async def list_districts(db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    comps = await _load_visible_competitions(db)
    counts: Counter[str] = Counter()
    national_online = 0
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
        if not st.is_registration_open:
            continue
        if c.district_code:
            counts[c.district_code] += 1
        elif c.scope in ("national", "international") or c.format == "online":
            national_online += 1
    dists = (await db.execute(select(District).order_by(District.code.asc()))).scalars().all()
    return [
        DistrictOut(
            code=d.code,
            province_code=d.province_code,
            name_en=d.name_en,
            name_si=d.name_si,
            name_ta=d.name_ta,
            open_count=counts[d.code] + national_online,
        )
        for d in dists
    ]


@router.get("/search", response_model=PaginatedCompetitionsOut)
async def search_competitions(
    request: Request,
    response: Response,
    q: str = Query(default=""),
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=50),
    user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    return await list_competitions(
        request=request,
        response=response,
        q=q,
        status=status,
        limit=limit,
        user=user,
        db=db,
    )


@router.get("/search/suggest", response_model=SearchSuggestOut)
async def search_suggest(
    q: str = Query(default="", max_length=120),
    db: AsyncSession = Depends(get_db),
):
    ql = q.strip().lower()
    suggestions: list[SearchSuggestionItem] = []
    comps = await _load_visible_competitions(db)
    orgs = (await db.execute(select(Organisation).where(Organisation.deleted_at.is_(None)))).scalars().all()
    cats = (await db.execute(select(Category).where(Category.parent_id.is_(None)))).scalars().all()

    matched_comps = []
    for c in comps:
        sc = _matches_query(c, ql) if ql else 1.0
        if sc > 0:
            matched_comps.append((c, sc))
    matched_comps.sort(key=lambda x: (-x[1], x[0].title))

    for c, _ in matched_comps[:6]:
        suggestions.append(
            SearchSuggestionItem(
                kind="competition",
                id=c.id,
                slug=c.slug,
                title=c.title,
                subtitle=f"{c.organiser.name} · {c.primary_category.name}",
            )
        )

    for o in orgs:
        if not ql or ql in o.name.lower() or trigram_similarity(ql, o.name) >= 0.35:
            suggestions.append(
                SearchSuggestionItem(
                    kind="organisation",
                    id=o.id,
                    slug=o.slug,
                    title=o.name,
                    subtitle=o.org_type.replace("_", " ").title(),
                )
            )
            if len([s for s in suggestions if s.kind == "organisation"]) >= 3:
                break

    for cat in cats:
        if not ql or ql in cat.name.lower() or (cat.name_si and ql in cat.name_si) or (cat.name_ta and ql in cat.name_ta):
            suggestions.append(
                SearchSuggestionItem(
                    kind="category",
                    id=cat.id,
                    slug=cat.slug,
                    title=cat.name,
                    subtitle="Category",
                )
            )

    return SearchSuggestOut(query=q, suggestions=suggestions[:12], total_matches=len(matched_comps))


@router.post("/eligibility/check", response_model=EligibilityCheckOut)
async def check_eligibility(payload: EligibilityCheckIn, db: AsyncSession = Depends(get_db)):
    comp = (
        await db.execute(
            select(Competition).where(
                Competition.slug == payload.competition_slug,
                Competition.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if not comp:
        raise AppError(code="NOT_FOUND", message="Competition not found.", status_code=404)
    return evaluate_eligibility(comp, payload)


@router.post("/newsletter/subscribe")
async def subscribe_newsletter(payload: NewsletterSubscribeIn, request: Request, db: AsyncSession = Depends(get_db)):
    enforce_rate_limit(request, "newsletter", limit=15)
    existing = (
        await db.execute(select(NewsletterSubscription).where(NewsletterSubscription.email == payload.email.lower()))
    ).scalar_one_or_none()
    if existing:
        existing.is_active = True
        existing.preferred_categories = payload.preferred_categories
        existing.education_level = payload.education_level
        await db.commit()
        return {"subscribed": True, "email": existing.email, "unsubscribe_token": existing.unsubscribe_token}

    token = secrets.token_urlsafe(32)
    sub = NewsletterSubscription(
        email=payload.email.lower(),
        preferred_categories=payload.preferred_categories,
        education_level=payload.education_level,
        is_active=True,
        unsubscribe_token=token,
    )
    db.add(sub)
    await db.commit()
    return {"subscribed": True, "email": sub.email, "unsubscribe_token": token}


@router.get("/newsletter/unsubscribe")
async def unsubscribe_newsletter(token: str, db: AsyncSession = Depends(get_db)):
    sub = (
        await db.execute(select(NewsletterSubscription).where(NewsletterSubscription.unsubscribe_token == token))
    ).scalar_one_or_none()
    if not sub:
        raise AppError(code="NOT_FOUND", message="Unsubscribe link not found or expired.", status_code=404)
    sub.is_active = False
    await db.commit()
    return {"unsubscribed": True, "email": sub.email}
