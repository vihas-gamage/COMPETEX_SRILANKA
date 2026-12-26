from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import create_signed_token
from app.models.competitions import Competition
from app.models.engagement import Notification, SavedCompetition
from app.models.users import User
from app.services.email_service import send_email
from app.services.status_engine import COLOMBO_TZ, compute_competition_status, format_deadline_colombo


def is_in_quiet_hours_colombo(now_utc: datetime, start_hour: int, end_hour: int) -> bool:
    local_hour = now_utc.astimezone(COLOMBO_TZ).hour
    if start_hour == end_hour:
        return False
    if start_hour < end_hour:
        return start_hour <= local_hour < end_hour
    return local_hour >= start_hour or local_hour < end_hour


async def create_notification_if_new(
    session: AsyncSession,
    *,
    user: User,
    competition: Competition | None,
    notification_type: str,
    dedupe_key: str,
    title: str,
    body: str,
    action_url: str | None = None,
    send_email_alert: bool = False,
    respect_quiet_hours: bool = True,
    now: datetime | None = None,
) -> Notification | None:
    existing = (
        await session.execute(
            select(Notification).where(
                Notification.user_id == user.id,
                Notification.dedupe_key == dedupe_key,
            )
        )
    ).scalar_one_or_none()
    if existing:
        return None

    now_utc = now or datetime.now(timezone.utc)
    notif = Notification(
        user_id=user.id,
        competition_id=competition.id if competition else None,
        notification_type=notification_type,
        dedupe_key=dedupe_key,
        title=title,
        body=body,
        action_url=action_url,
        channel="email+in_app" if send_email_alert else "in_app",
        sent_at=now_utc,
    )
    session.add(notif)
    await session.flush()

    prefs = user.notification_preferences
    email_allowed = send_email_alert and (prefs is None or prefs.email_enabled)
    if email_allowed and respect_quiet_hours and prefs is not None:
        if is_in_quiet_hours_colombo(now_utc, prefs.quiet_hours_start_colombo, prefs.quiet_hours_end_colombo):
            email_allowed = False

    if email_allowed:
        settings = get_settings()
        unsub_token = create_signed_token({"uid": user.id}, salt="email-unsub")
        unsub_url = f"{settings.api_url}/api/v1/notifications/unsubscribe?token={unsub_token}"
        send_email(
            to_email=user.email,
            subject=f"[COMPETEX] {title}",
            text_body=f"{body}\n\nView details: {settings.app_url}{action_url or ''}",
            unsubscribe_url=unsub_url,
        )

    return notif


async def notify_savers_deadline_extended(
    session: AsyncSession,
    competition: Competition,
    old_deadline: datetime | None,
    new_deadline: datetime,
    now: datetime | None = None,
) -> int:
    rows = (
        await session.execute(
            select(User)
            .join(SavedCompetition, SavedCompetition.user_id == User.id)
            .where(SavedCompetition.competition_id == competition.id, User.deleted_at.is_(None))
        )
    ).scalars().all()

    old_str = format_deadline_colombo(old_deadline, competition.registration_deadline_precision)
    new_str = format_deadline_colombo(new_deadline, competition.registration_deadline_precision)
    sent = 0
    for user in rows:
        prefs = user.notification_preferences
        if prefs and not prefs.alert_deadline_extension:
            continue
        created = await create_notification_if_new(
            session,
            user=user,
            competition=competition,
            notification_type="deadline_extended",
            dedupe_key=f"ext:{competition.id}:{new_deadline.date().isoformat()}",
            title=f"Deadline extended: {competition.title}",
            body=f"Good news! {competition.title} extended its registration deadline ({old_str} -> {new_str}).",
            action_url=f"/competitions/{competition.slug}",
            send_email_alert=True,
            respect_quiet_hours=False,
            now=now,
        )
        if created:
            sent += 1
    return sent


async def dispatch_deadline_reminders(
    session: AsyncSession,
    now: datetime | None = None,
    respect_quiet_hours: bool = False,
) -> int:
    """Send 7-day and 1-day deadline reminders for open saved competitions. Never reminds for expired items."""
    now_utc = now or datetime.now(timezone.utc)
    rows = (
        await session.execute(
            select(SavedCompetition, User, Competition)
            .join(User, User.id == SavedCompetition.user_id)
            .join(Competition, Competition.id == SavedCompetition.competition_id)
            .where(
                User.deleted_at.is_(None),
                Competition.deleted_at.is_(None),
                Competition.registration_deadline.is_not(None),
            )
        )
    ).all()

    dispatched = 0
    for _saved, user, comp in rows:
        st = compute_competition_status(
            registration_start=comp.registration_start,
            registration_deadline=comp.registration_deadline,
            registration_deadline_precision=comp.registration_deadline_precision,
            competition_start=comp.competition_start,
            competition_end=comp.competition_end,
            status_override=comp.status_override,
            now=now_utc,
        )
        if not st.is_registration_open or st.seconds_remaining is None:
            continue

        remaining = timedelta(seconds=st.seconds_remaining)
        prefs = user.notification_preferences

        if remaining <= timedelta(days=1) and (prefs is None or prefs.remind_1_day):
            notif = await create_notification_if_new(
                session,
                user=user,
                competition=comp,
                notification_type="deadline_1d",
                dedupe_key=f"rem1d:{comp.id}:{comp.registration_deadline.date().isoformat()}",
                title=f"Closes tomorrow: {comp.title}",
                body=f"Registration for {comp.title} closes {st.deadline_display} (Asia/Colombo). Register on the official site before time runs out.",
                action_url=f"/competitions/{comp.slug}",
                send_email_alert=True,
                respect_quiet_hours=respect_quiet_hours,
                now=now_utc,
            )
            if notif:
                dispatched += 1
        elif remaining <= timedelta(days=7) and (prefs is None or prefs.remind_7_days):
            notif = await create_notification_if_new(
                session,
                user=user,
                competition=comp,
                notification_type="deadline_7d",
                dedupe_key=f"rem7d:{comp.id}:{comp.registration_deadline.date().isoformat()}",
                title=f"7 days left: {comp.title}",
                body=f"Reminder: {comp.title} closes {st.deadline_display} (Asia/Colombo).",
                action_url=f"/competitions/{comp.slug}",
                send_email_alert=True,
                respect_quiet_hours=respect_quiet_hours,
                now=now_utc,
            )
            if notif:
                dispatched += 1

    await session.flush()
    return dispatched
