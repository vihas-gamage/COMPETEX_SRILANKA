from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

COLOMBO_TZ = ZoneInfo("Asia/Colombo")
CLOSING_SOON_WINDOW_DAYS = 14
URGENT_WINDOW_DAYS = 3
CRITICAL_WINDOW_HOURS = 24

OPEN_STATUSES = frozenset({"open", "closing_soon"})
EXPIRED_STATUSES = frozenset({"closed", "completed", "cancelled"})


def ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def colombo_date_end_to_utc(d: date) -> datetime:
    """
    A deadline announced as a date only means 23:59:59 Asia/Colombo on that date,
    stored as UTC timestamptz (18:29:59 UTC of the same calendar day).
    """
    local_end = datetime.combine(d, time(23, 59, 59), tzinfo=COLOMBO_TZ)
    return local_end.astimezone(timezone.utc)


def normalize_deadline(dt: datetime | None, precision: str = "unknown") -> datetime | None:
    if dt is None:
        return None
    if precision == "day":
        local_dt = ensure_utc(dt).astimezone(COLOMBO_TZ)
        return colombo_date_end_to_utc(local_dt.date())
    return ensure_utc(dt)


def format_deadline_colombo(dt: datetime | None, precision: str = "unknown") -> str:
    """Format deadline in Asia/Colombo without inventing clock times for date-only deadlines."""
    if dt is None or precision == "unknown":
        return "Not announced"
    local_dt = ensure_utc(dt).astimezone(COLOMBO_TZ)
    if precision == "month":
        return local_dt.strftime("%b %Y")
    if precision == "day":
        return f"by {local_dt.strftime('%d %b %Y')}"
    return local_dt.strftime("%d %b %Y, %H:%M SLST")


@dataclass(frozen=True)
class ComputedStatusResult:
    status: str  # upcoming | open | closing_soon | closed | ongoing | completed | postponed | cancelled
    is_registration_open: bool
    urgency: str  # open | soon | urgent | critical | closed | unknown
    seconds_remaining: int | None
    deadline_display: str


def compute_competition_status(
    *,
    registration_start: datetime | None = None,
    registration_deadline: datetime | None = None,
    registration_deadline_precision: str = "unknown",
    competition_start: datetime | None = None,
    competition_end: datetime | None = None,
    status_override: str | None = None,
    now: datetime | None = None,
) -> ComputedStatusResult:
    """
    Single source of truth for competition status computation.
    Rules enforced:
    1. Explicit overrides ('postponed', 'cancelled') take precedence.
    2. Date-only deadlines ('day' precision) close at 23:59:59 Asia/Colombo.
    3. Once registration_deadline has passed, registration is NEVER open or closing_soon.
    4. Event dates passing NEVER prematurely close registration while registration_deadline is in the future.
    5. Registration closing does not mark an ongoing event completed until competition_end passes.
    """
    now_utc = ensure_utc(now) or datetime.now(timezone.utc)
    reg_start = ensure_utc(registration_start)
    reg_deadline = normalize_deadline(registration_deadline, registration_deadline_precision)
    comp_start = ensure_utc(competition_start)
    comp_end = ensure_utc(competition_end)
    deadline_display = format_deadline_colombo(reg_deadline, registration_deadline_precision)

    if status_override in ("postponed", "cancelled"):
        return ComputedStatusResult(
            status=status_override,
            is_registration_open=False,
            urgency="closed",
            seconds_remaining=None,
            deadline_display=deadline_display,
        )

    # Registration deadline has passed -> NEVER open / closing_soon
    if reg_deadline is not None and now_utc > reg_deadline:
        if comp_end is not None and now_utc > comp_end:
            st = "completed"
        elif comp_start is not None and now_utc >= comp_start:
            st = "ongoing"
        else:
            st = "closed"
        return ComputedStatusResult(
            status=st,
            is_registration_open=False,
            urgency="closed",
            seconds_remaining=0,
            deadline_display=deadline_display,
        )

    # Registration has not opened yet
    if reg_start is not None and now_utc < reg_start:
        secs = int((reg_deadline - now_utc).total_seconds()) if reg_deadline else None
        return ComputedStatusResult(
            status="upcoming",
            is_registration_open=False,
            urgency="open",
            seconds_remaining=secs,
            deadline_display=deadline_display,
        )

    # Registration deadline is in the future (even if an early stage/event date already began!)
    if reg_deadline is not None:
        delta = reg_deadline - now_utc
        secs = max(0, int(delta.total_seconds()))
        if delta <= timedelta(hours=CRITICAL_WINDOW_HOURS):
            return ComputedStatusResult(
                status="closing_soon",
                is_registration_open=True,
                urgency="critical",
                seconds_remaining=secs,
                deadline_display=deadline_display,
            )
        if delta <= timedelta(days=URGENT_WINDOW_DAYS):
            return ComputedStatusResult(
                status="closing_soon",
                is_registration_open=True,
                urgency="urgent",
                seconds_remaining=secs,
                deadline_display=deadline_display,
            )
        if delta <= timedelta(days=CLOSING_SOON_WINDOW_DAYS):
            return ComputedStatusResult(
                status="closing_soon",
                is_registration_open=True,
                urgency="soon",
                seconds_remaining=secs,
                deadline_display=deadline_display,
            )
        return ComputedStatusResult(
            status="open",
            is_registration_open=True,
            urgency="open",
            seconds_remaining=secs,
            deadline_display=deadline_display,
        )

    # No explicit registration deadline announced
    if comp_end is not None and now_utc > comp_end:
        return ComputedStatusResult(
            status="completed",
            is_registration_open=False,
            urgency="closed",
            seconds_remaining=None,
            deadline_display=deadline_display,
        )

    return ComputedStatusResult(
        status="open",
        is_registration_open=True,
        urgency="unknown",
        seconds_remaining=None,
        deadline_display=deadline_display,
    )
