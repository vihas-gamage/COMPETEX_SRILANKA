from datetime import datetime, timezone

from app.models.competitions import Competition, CompetitionUpdate
from app.services.notification_service import notify_savers_deadline_extended
from app.services.status_engine import (
    compute_competition_status,
    ensure_utc,
    format_deadline_colombo,
    normalize_deadline,
)
from sqlalchemy.ext.asyncio import AsyncSession


async def apply_deadline_update(
    session: AsyncSession,
    competition: Competition,
    *,
    new_deadline: datetime,
    new_precision: str | None = None,
    source_url: str | None = None,
    now: datetime | None = None,
) -> dict:
    """
    Update a competition's deadline, log CompetitionUpdate history, recompute status,
    and automatically notify all users who saved the competition if extended.
    """
    now_utc = ensure_utc(now) or datetime.now(timezone.utc)
    precision = new_precision or competition.registration_deadline_precision or "day"
    old_deadline = ensure_utc(competition.registration_deadline)
    normalized_new = normalize_deadline(new_deadline, precision)

    is_extension = old_deadline is None or (normalized_new is not None and normalized_new > old_deadline)
    old_str = format_deadline_colombo(old_deadline, competition.registration_deadline_precision)
    new_str = format_deadline_colombo(normalized_new, precision)

    competition.registration_deadline = normalized_new
    competition.registration_deadline_precision = precision
    competition.last_verified_at = now_utc

    update_row = CompetitionUpdate(
        competition_id=competition.id,
        change_type="deadline_extended" if is_extension else "deadline_changed",
        field_name="registration_deadline",
        old_value=old_str,
        new_value=new_str,
        summary=(
            f"Deadline extended ({old_str} -> {new_str})"
            if is_extension
            else f"Deadline updated ({old_str} -> {new_str})"
        ),
        source_url=source_url or competition.official_source_url,
        detected_at=now_utc,
    )
    session.add(update_row)
    await session.flush()

    notified = 0
    if is_extension and normalized_new is not None:
        notified = await notify_savers_deadline_extended(
            session, competition, old_deadline, normalized_new, now=now_utc
        )

    st = compute_competition_status(
        registration_start=competition.registration_start,
        registration_deadline=competition.registration_deadline,
        registration_deadline_precision=competition.registration_deadline_precision,
        competition_start=competition.competition_start,
        competition_end=competition.competition_end,
        status_override=competition.status_override,
        now=now_utc,
    )
    return {
        "is_extension": is_extension,
        "new_status": st.status,
        "is_registration_open": st.is_registration_open,
        "notified_users": notified,
    }
