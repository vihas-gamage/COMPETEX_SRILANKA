import asyncio
import csv
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal, Base, engine, ensure_status_view
from app.core.security import hash_password
from app.db.categories_data import CATEGORIES
from app.db.seed_competitions import REAL_COMPETITIONS, VERIFIED_AT
from app.db.sri_lanka_geo import DISTRICTS, PROVINCES
from app.models import (
    Category,
    Competition,
    CompetitionCategory,
    CompetitionSource,
    CompetitionUpdate,
    District,
    FieldProvenance,
    Organisation,
    Province,
    Source,
    User,
    UserNotificationPreference,
    UserProfile,
    UserRole,
)
from app.services.text_utils import canonicalize_url, normalize_title, slugify


def _find_research_csv() -> Path | None:
    candidates = [
        Path(__file__).resolve().parents[4] / "research" / "source-directory.csv",
        Path("/workspace/research/source-directory.csv"),
        Path("research/source-directory.csv"),
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


async def seed_database(session: AsyncSession) -> dict[str, int]:
    counts = {"provinces": 0, "districts": 0, "categories": 0, "sources": 0, "organisations": 0, "competitions": 0}

    # 1. Provinces & Districts
    for prov in PROVINCES:
        existing = await session.get(Province, prov["code"])
        if not existing:
            session.add(Province(**prov))
            counts["provinces"] += 1
    await session.flush()

    for dist in DISTRICTS:
        existing = await session.get(District, dist["code"])
        if not existing:
            session.add(District(**dist))
            counts["districts"] += 1
    await session.flush()

    # 2. Categories & Subcategories
    cat_by_slug: dict[str, Category] = {}
    res = await session.execute(select(Category))
    for c in res.scalars().all():
        cat_by_slug[c.slug] = c

    for cdata in CATEGORIES:
        parent = cat_by_slug.get(cdata["slug"])
        if not parent:
            parent = Category(
                slug=cdata["slug"],
                name=cdata["name"],
                name_si=cdata["name_si"],
                name_ta=cdata["name_ta"],
                description=cdata["description"],
                icon=cdata["icon"],
                color_token=cdata["color_token"],
                sort_order=cdata["sort_order"],
            )
            session.add(parent)
            await session.flush()
            cat_by_slug[parent.slug] = parent
            counts["categories"] += 1

        for idx, (sub_slug, sub_name, sub_icon) in enumerate(cdata["subcategories"], start=1):
            if sub_slug not in cat_by_slug:
                sub = Category(
                    slug=sub_slug,
                    name=sub_name,
                    icon=sub_icon,
                    color_token=cdata["color_token"],
                    parent_id=parent.id,
                    sort_order=idx,
                )
                session.add(sub)
                await session.flush()
                cat_by_slug[sub.slug] = sub
                counts["categories"] += 1

    # 3. Sources from research/source-directory.csv
    csv_path = _find_research_csv()
    source_by_url: dict[str, Source] = {}
    existing_sources = (await session.execute(select(Source))).scalars().all()
    for s in existing_sources:
        source_by_url[s.url] = s

    if csv_path:
        with csv_path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                url = row["url"].strip()
                if url in source_by_url:
                    continue
                checked = None
                if row.get("checked_at"):
                    try:
                        checked = datetime.fromisoformat(row["checked_at"])
                    except ValueError:
                        checked = VERIFIED_AT
                status = row.get("status", "unverified")
                src = Source(
                    external_id=row.get("id"),
                    name=row["name"].strip(),
                    org_type=row.get("org_type", "institution"),
                    url=url,
                    country="LK",
                    supported_categories=[c.strip() for c in row.get("categories", "").split(",") if c.strip()],
                    discovery_method=row.get("discovery_method", "html"),
                    robots_allows=row.get("robots_allows", "unknown"),
                    tos_notes=row.get("tos_notes") or None,
                    status=status,
                    reliability_rating=0.9 if status == "verified" else 0.5,
                    health_score=1.0 if status == "verified" else 0.3,
                    last_checked_at=checked,
                    last_successful_at=checked if status == "verified" else None,
                    is_enabled=(status == "verified"),
                )
                session.add(src)
                source_by_url[url] = src
                counts["sources"] += 1
        await session.flush()

    # 4. Organisations & Real Competitions (from research/competition-evidence.md ONLY)
    org_by_slug: dict[str, Organisation] = {}
    for o in (await session.execute(select(Organisation))).scalars().all():
        org_by_slug[o.slug] = o

    comp_by_slug: dict[str, Competition] = {}
    for comp in (await session.execute(select(Competition))).scalars().all():
        comp_by_slug[comp.slug] = comp

    for item in REAL_COMPETITIONS:
        org_slug = slugify(item["organiser_name"])
        org = org_by_slug.get(org_slug)
        if not org:
            org = Organisation(
                slug=org_slug,
                name=item["organiser_name"],
                org_type=item["organiser_type"],
                website_url=item["organiser_url"],
                country="LK",
                province_code=item.get("province_code"),
                district_code=item.get("district_code"),
                # Honest trust model: seeded research entities are 'unverified' until an official
                # organiser account completes admin verification; source_confirmed is shown on competitions.
                verification_status="unverified",
            )
            session.add(org)
            await session.flush()
            org_by_slug[org_slug] = org
            counts["organisations"] += 1

        if item["slug"] in comp_by_slug:
            continue

        primary_cat = cat_by_slug[item["primary_category"]]
        sub_cat = cat_by_slug.get(item.get("subcategory", ""))

        comp = Competition(
            slug=item["slug"],
            title=item["title"],
            normalized_title=normalize_title(item["title"]),
            short_description=item["short_description"],
            description=item["description"],
            organiser_id=org.id,
            primary_category_id=primary_cat.id,
            subcategory_id=sub_cat.id if sub_cat else None,
            eligibility_summary=item["eligibility_summary"],
            education_levels=item.get("education_levels", []),
            al_streams=item.get("al_streams", []),
            min_age=item.get("min_age"),
            max_age=item.get("max_age"),
            participation_type=item.get("participation_type", "both"),
            team_min=item.get("team_min"),
            team_max=item.get("team_max"),
            nationality_restriction=item.get("nationality_restriction"),
            scope=item.get("scope", "national"),
            location_text=item.get("location_text"),
            province_code=item.get("province_code"),
            district_code=item.get("district_code"),
            format=item.get("format", "hybrid"),
            prize_amount=Decimal(str(item["prize_amount"])) if item.get("prize_amount") else None,
            prize_currency=item.get("prize_currency", "LKR"),
            prize_summary=item.get("prize_summary"),
            registration_start=item.get("registration_start"),
            registration_start_precision=item.get("registration_start_precision", "unknown"),
            registration_deadline=item.get("registration_deadline"),
            registration_deadline_precision=item.get("registration_deadline_precision", "unknown"),
            competition_start=item.get("competition_start"),
            competition_start_precision=item.get("competition_start_precision", "unknown"),
            competition_end=item.get("competition_end"),
            competition_end_precision=item.get("competition_end_precision", "unknown"),
            announcement_published_at=VERIFIED_AT,
            last_verified_at=VERIFIED_AT,
            registration_url=item.get("registration_url"),
            canonical_registration_url=canonicalize_url(item.get("registration_url")),
            official_source_url=item["official_source_url"],
            verification_status=item.get("verification_status", "source_confirmed"),
            featured=item.get("featured", False),
            is_published=True,
            is_fixture=False,
            search_keywords=item.get("search_keywords"),
        )
        session.add(comp)
        await session.flush()

        # Link categories
        session.add(CompetitionCategory(competition_id=comp.id, category_id=primary_cat.id))
        if sub_cat:
            session.add(CompetitionCategory(competition_id=comp.id, category_id=sub_cat.id))

        # Supporting source record
        matched_src = source_by_url.get(item["organiser_url"]) or source_by_url.get(item["official_source_url"])
        session.add(
            CompetitionSource(
                competition_id=comp.id,
                source_id=matched_src.id if matched_src else None,
                source_name=item["organiser_name"],
                source_url=item["official_source_url"],
                is_primary=True,
                last_checked_at=VERIFIED_AT,
            )
        )

        # Field-level provenance
        for fname, snippet in item.get("evidence", {}).items():
            fval = str(getattr(comp, fname, item.get(fname, snippet)))
            session.add(
                FieldProvenance(
                    competition_id=comp.id,
                    field_name=fname,
                    field_value=fval,
                    source_id=matched_src.id if matched_src else None,
                    source_url=item["official_source_url"],
                    evidence_text=snippet,
                    confidence=0.95,
                    extracted_at=VERIFIED_AT,
                )
            )

        # Known change history (e.g., documented extensions)
        for upd in item.get("updates", []):
            session.add(
                CompetitionUpdate(
                    competition_id=comp.id,
                    change_type=upd["change_type"],
                    field_name=upd.get("field_name"),
                    old_value=upd.get("old_value"),
                    new_value=upd.get("new_value"),
                    summary=upd["summary"],
                    source_url=item["official_source_url"],
                    detected_at=VERIFIED_AT,
                )
            )

        counts["competitions"] += 1

    # 5. Bootstrap local development admin account (only if no admin exists)
    admin_email = "admin@competex.lk"
    existing_admin = (await session.execute(select(User).where(User.email == admin_email))).scalar_one_or_none()
    if not existing_admin:
        admin = User(
            email=admin_email,
            password_hash=hash_password("CompetexAdmin!2026"),
            full_name="COMPETEX Administrator",
            is_email_verified=True,
            is_active=True,
        )
        session.add(admin)
        await session.flush()
        for role_name in ("user", "reviewer", "admin"):
            session.add(UserRole(user_id=admin.id, role=role_name))
        session.add(UserProfile(user_id=admin.id, onboarding_completed=True))
        session.add(UserNotificationPreference(user_id=admin.id))

    await session.commit()
    return counts


async def run_seed() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await ensure_status_view(conn)
    async with AsyncSessionLocal() as session:
        counts = await seed_database(session)
    print(f"Seed complete: {counts}")


if __name__ == "__main__":
    asyncio.run(run_seed())
