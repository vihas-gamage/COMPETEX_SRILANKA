from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Competition, Notification, SavedCompetition, User
from app.services.status_engine import (
    COLOMBO_TZ,
    colombo_date_end_to_utc,
    compute_competition_status,
    format_deadline_colombo,
)
from workers.monitoring.monitor import apply_deadline_update


@pytest.mark.asyncio
async def test_expired_registration_never_listed_open(client, db_session: AsyncSession):
    """Non-negotiable §2.6: Expired registration MUST NEVER appear in Open, Closing Soon, Featured, or Recommendations."""
    # Verify real expired 2026 competition (SLRC 2026, deadline 2026-03-08) is present in DB
    slrc = (
        await db_session.execute(select(Competition).where(Competition.slug == "sri-lankan-robotics-challenge-slrc-2026"))
    ).scalar_one()
    assert slrc.registration_deadline is not None

    # Mark it featured=True in DB to test that even featured expired items are excluded from /featured
    slrc.featured = True
    await db_session.commit()

    # Check SQL view agrees it is NOT open or closing_soon
    view_status = (
        await db_session.execute(
            text("SELECT computed_status FROM v_competitions_with_status WHERE slug = :s"),
            {"s": slrc.slug},
        )
    ).scalar_one()
    assert view_status in ("closed", "completed")

    for endpoint in (
        "/api/v1/competitions?status=open",
        "/api/v1/competitions?status=closing_soon",
        "/api/v1/competitions/featured",
        "/api/v1/competitions/closing-soon",
    ):
        resp = await client.get(endpoint)
        assert resp.status_code == 200
        body = resp.json()
        items = body["items"] if isinstance(body, dict) else body
        slugs = [item["slug"] for item in items]
        assert slrc.slug not in slugs, f"Expired competition leaked into {endpoint}"
        for item in items:
            assert item["is_registration_open"] is True
            assert item["computed_status"] in ("open", "closing_soon")


def test_date_only_deadline_closes_at_2359_colombo():
    """Date-only deadline closes at 23:59:59 Asia/Colombo (18:29:59 UTC) and never invents a clock time in display."""
    target_date = date(2026, 12, 14)
    deadline_utc = colombo_date_end_to_utc(target_date)
    assert deadline_utc == datetime(2026, 12, 14, 18, 29, 59, tzinfo=timezone.utc)

    # 23:59:58 Asia/Colombo -> STILL OPEN (closing_soon, critical)
    just_before = datetime(2026, 12, 14, 23, 59, 58, tzinfo=COLOMBO_TZ)
    res_before = compute_competition_status(
        registration_deadline=deadline_utc,
        registration_deadline_precision="day",
        now=just_before,
    )
    assert res_before.is_registration_open is True
    assert res_before.status == "closing_soon"
    assert res_before.urgency == "critical"
    assert res_before.deadline_display == "by 14 Dec 2026"
    assert ":" not in res_before.deadline_display  # Never invent clock time!

    # 00:00:00 next day Asia/Colombo -> CLOSED
    just_after = datetime(2026, 12, 15, 0, 0, 0, tzinfo=COLOMBO_TZ)
    res_after = compute_competition_status(
        registration_deadline=deadline_utc,
        registration_deadline_precision="day",
        now=just_after,
    )
    assert res_after.is_registration_open is False
    assert res_after.status == "closed"
    assert format_deadline_colombo(None, "unknown") == "Not announced"


def test_event_date_passed_does_not_close_registration_incorrectly():
    """
    A multi-stage competition whose early event/kickoff date has passed MUST remain open
    if its registration_deadline is explicitly still in the future.
    """
    now = datetime(2026, 12, 20, 10, 0, 0, tzinfo=COLOMBO_TZ)
    kickoff_past = datetime(2026, 12, 14, 9, 0, 0, tzinfo=COLOMBO_TZ)
    reg_future = colombo_date_end_to_utc(date(2027, 1, 7))
    event_end_future = colombo_date_end_to_utc(date(2027, 1, 14))

    res = compute_competition_status(
        registration_deadline=reg_future,
        registration_deadline_precision="day",
        competition_start=kickoff_past,
        competition_end=event_end_future,
        now=now,
    )
    assert res.is_registration_open is True
    assert res.status == "open"


@pytest.mark.asyncio
async def test_deadline_extension_updates_status_and_notifies_savers(db_session: AsyncSession):
    """Extending a closed competition's deadline reopens it, logs history, and notifies savers."""
    comp = (
        await db_session.execute(select(Competition).where(Competition.slug == "sliit-robofest-2026"))
    ).scalar_one()
    user = (await db_session.execute(select(User).where(User.email == "admin@competex.lk"))).scalar_one()

    db_session.add(SavedCompetition(user_id=user.id, competition_id=comp.id))
    await db_session.commit()

    future_dl = datetime.now(timezone.utc) + timedelta(days=5)
    outcome = await apply_deadline_update(db_session, comp, new_deadline=future_dl, new_precision="day")
    await db_session.commit()

    assert outcome["is_extension"] is True
    assert outcome["is_registration_open"] is True
    assert outcome["new_status"] == "closing_soon"
    assert outcome["notified_users"] == 1

    notif = (
        await db_session.execute(
            select(Notification).where(
                Notification.user_id == user.id,
                Notification.competition_id == comp.id,
                Notification.notification_type == "deadline_extended",
            )
        )
    ).scalar_one_or_none()
    assert notif is not None
    assert "Deadline extended" in notif.title
