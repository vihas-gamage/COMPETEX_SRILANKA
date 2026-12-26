from datetime import datetime, timezone

from app.models.competitions import Competition
from app.models.users import UserProfile
from app.services.status_engine import compute_competition_status

LEVEL_LABELS = {
    "school": "school student",
    "ol": "O/L student",
    "al": "A/L student",
    "diploma": "diploma/HND student",
    "undergraduate": "undergraduate",
    "postgraduate": "postgraduate",
    "graduate": "graduate",
    "professional": "professional",
    "open": "competitor",
}


def score_recommendation(
    comp: Competition,
    profile: UserProfile | None,
    saved_category_slugs: set[str],
    now: datetime | None = None,
) -> tuple[float, str] | None:
    """
    Transparent, explainable recommendation scorer.
    1. Hard filter: Expired / closed competitions NEVER recommended.
    2. Hard filter: Explicit education-level or age mismatch excluded.
    3. Transparent weighted score: interests (40) + education match (25) + deadline proximity (15)
       + format/location match (10) + behavioural saves (10).
    """
    st = compute_competition_status(
        registration_start=comp.registration_start,
        registration_deadline=comp.registration_deadline,
        registration_deadline_precision=comp.registration_deadline_precision,
        competition_start=comp.competition_start,
        competition_end=comp.competition_end,
        status_override=comp.status_override,
        now=now or datetime.now(timezone.utc),
    )
    if not st.is_registration_open:
        return None

    score = 10.0
    reasons: list[str] = []

    if profile:
        allowed_levels = set(comp.education_levels or [])
        if profile.education_level and allowed_levels and "open" not in allowed_levels:
            if profile.education_level not in allowed_levels:
                return None
            score += 25.0
            label = LEVEL_LABELS.get(profile.education_level, profile.education_level)
            reasons.append(f"you're a {label}")
        elif "open" in allowed_levels:
            score += 10.0

        if profile.age is not None:
            if comp.min_age is not None and profile.age < comp.min_age:
                return None
            if comp.max_age is not None and profile.age > comp.max_age:
                return None

        interests = set(profile.interest_category_slugs or [])
        cat_slug = comp.primary_category.slug if comp.primary_category else ""
        sub_slug = comp.subcategory.slug if comp.subcategory else ""
        if cat_slug in interests or (sub_slug and sub_slug in interests):
            score += 40.0
            cat_name = comp.subcategory.name if (sub_slug in interests and comp.subcategory) else (
                comp.primary_category.name if comp.primary_category else "this category"
            )
            reasons.append(f"interested in {cat_name}")

        if profile.preferred_formats and comp.format in profile.preferred_formats:
            score += 8.0
            reasons.append(f"prefer {comp.format} events")

        if profile.district_code and comp.district_code == profile.district_code:
            score += 7.0
            reasons.append("in your district")
        elif comp.format == "online":
            score += 5.0

    cat_slug = comp.primary_category.slug if comp.primary_category else ""
    if cat_slug in saved_category_slugs:
        score += 10.0
        if not reasons:
            reasons.append(f"similar to your saved {comp.primary_category.name} competitions")

    if st.status == "closing_soon":
        score += 15.0
        reasons.append("closing soon")

    if comp.featured:
        score += 5.0

    if reasons:
        explanation = "Because " + " and ".join(reasons[:2])
    else:
        explanation = "Open Sri Lankan opportunity matching active national categories"

    return score, explanation
