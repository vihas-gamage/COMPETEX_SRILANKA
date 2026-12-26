from datetime import datetime, timedelta, timezone

from app.models.competitions import Competition
from app.services.status_engine import COLOMBO_TZ, ensure_utc


def _escape_ics(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def build_competition_ics(comp: Competition, site_url: str) -> str:
    now_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//COMPETEX Sri Lanka//Competition Calendar//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_escape_ics(comp.title)}",
        "X-WR-TIMEZONE:Asia/Colombo",
    ]

    detail_url = f"{site_url.rstrip('/')}/competitions/{comp.slug}"

    if comp.registration_deadline:
        dt_utc = ensure_utc(comp.registration_deadline)
        dt_local = dt_utc.astimezone(COLOMBO_TZ)
        if comp.registration_deadline_precision == "day":
            day_str = dt_local.strftime("%Y%m%d")
            next_day = (dt_local.date() + timedelta(days=1)).strftime("%Y%m%d")
            dtstart = f"DTSTART;VALUE=DATE:{day_str}"
            dtend = f"DTEND;VALUE=DATE:{next_day}"
        else:
            dtstart = f"DTSTART:{dt_utc.strftime('%Y%m%dT%H%M%SZ')}"
            dtend = f"DTEND:{(dt_utc + timedelta(hours=1)).strftime('%Y%m%dT%H%M%SZ')}"

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:reg-{comp.id}@competex.lk",
            f"DTSTAMP:{now_stamp}",
            dtstart,
            dtend,
            f"SUMMARY:{_escape_ics('Registration Deadline: ' + comp.title)}",
            f"DESCRIPTION:{_escape_ics(comp.short_description + ' | Official source: ' + comp.official_source_url + ' | COMPETEX: ' + detail_url)}",
            f"URL:{comp.registration_url or comp.official_source_url}",
            "END:VEVENT",
        ])

    if comp.competition_start:
        start_utc = ensure_utc(comp.competition_start)
        end_utc = ensure_utc(comp.competition_end) or (start_utc + timedelta(hours=4))
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:event-{comp.id}@competex.lk",
            f"DTSTAMP:{now_stamp}",
            f"DTSTART:{start_utc.strftime('%Y%m%dT%H%M%SZ')}",
            f"DTEND:{end_utc.strftime('%Y%m%dT%H%M%SZ')}",
            f"SUMMARY:{_escape_ics(comp.title)}",
            f"LOCATION:{_escape_ics(comp.location_text or 'Sri Lanka')}",
            f"DESCRIPTION:{_escape_ics(comp.short_description + ' | COMPETEX: ' + detail_url)}",
            f"URL:{detail_url}",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
