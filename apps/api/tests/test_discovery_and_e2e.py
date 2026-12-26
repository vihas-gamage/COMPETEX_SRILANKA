import io
import socket
from datetime import datetime, timedelta, timezone

import pytest
from aiosmtpd.controller import Controller
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models import Competition, CompetitionSource, Organisation
from app.services.notification_service import dispatch_deadline_reminders
from app.services.text_utils import normalize_title
from workers.dedupe.deduplicator import merge_competitions, score_duplicate_pair, split_merged_decision


class _MemorySMTPHandler:
    def __init__(self) -> None:
        self.messages: list[str] = []

    async def handle_DATA(self, server, session, envelope):
        self.messages.append(envelope.content.decode("utf-8", errors="replace"))
        return "250 Message accepted"


@pytest.mark.asyncio
async def test_duplicate_announcements_merge_and_keep_all_sources(db_session: AsyncSession):
    """§3.4 & §16: Duplicate announcements merge cleanly, retain ALL source URLs, and are reversible via split."""
    primary = (
        await db_session.execute(select(Competition).where(Competition.slug == "sahasak-nimavum-2027-international-inventions"))
    ).scalar_one()
    org = await db_session.get(Organisation, primary.organiser_id)

    duplicate = Competition(
        slug="sahasak-nimavum-2027-repost-news",
        title="Sahasak Nimavum 2027 International Inventions Competition",
        normalized_title=normalize_title("Sahasak Nimavum 2027 International Inventions Competition"),
        short_description="Reposted announcement of Sahasak Nimavum 2027.",
        description="Reposted press release.",
        organiser_id=org.id,
        primary_category_id=primary.primary_category_id,
        eligibility_summary="Inventors",
        education_levels=["open"],
        format="hybrid",
        registration_deadline=primary.registration_deadline,
        registration_deadline_precision="day",
        official_source_url="https://www.ifia.com/sahasak-nimavum-2027",
        verification_status="source_confirmed",
        is_published=True,
    )
    db_session.add(duplicate)
    await db_session.flush()
    db_session.add(
        CompetitionSource(
            competition_id=duplicate.id,
            source_name="IFIA",
            source_url="https://www.ifia.com/sahasak-nimavum-2027",
            is_primary=True,
        )
    )
    await db_session.commit()

    score = score_duplicate_pair(
        title_a=primary.title,
        title_b=duplicate.title,
        organiser_a=org.name,
        organiser_b=org.name,
        deadline_a=primary.registration_deadline,
        deadline_b=duplicate.registration_deadline,
    )
    assert score.score >= 0.80
    assert score.verdict == "auto_merge"

    decision = await merge_competitions(
        db_session,
        primary_id=primary.id,
        duplicate_id=duplicate.id,
        similarity_score=score.score,
        signals=score.signals,
    )
    await db_session.commit()

    sources = (
        await db_session.execute(select(CompetitionSource).where(CompetitionSource.competition_id == primary.id))
    ).scalars().all()
    urls = {s.source_url for s in sources}
    assert "https://slic.gov.lk" in urls
    assert "https://www.ifia.com/sahasak-nimavum-2027" in urls

    await db_session.refresh(duplicate)
    assert duplicate.is_published is False
    assert duplicate.merged_into_id == primary.id

    # Verify merge is reversible
    split_dec = await split_merged_decision(db_session, decision_id=decision.id)
    await db_session.commit()
    assert split_dec.decision == "split"
    await db_session.refresh(duplicate)
    assert duplicate.is_published is True
    assert duplicate.merged_into_id is None


@pytest.mark.asyncio
async def test_e2e_search_filter_detail_save_and_reminder_email(client, db_session: AsyncSession, monkeypatch):
    """End-to-end (§16): search -> filter -> open detail -> save -> receive real SMTP reminder email."""
    # Start local in-process SMTP server (same protocol as Mailpit) on an ephemeral free port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        smtp_port = s.getsockname()[1]

    handler = _MemorySMTPHandler()
    controller = Controller(handler, hostname="127.0.0.1", port=smtp_port)
    controller.start()
    try:
        monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
        monkeypatch.setenv("SMTP_HOST", "127.0.0.1")
        monkeypatch.setenv("SMTP_PORT", str(smtp_port))
        get_settings.cache_clear()

        # 1. Register user
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "student@uom.lk", "password": "StudentPass!2026", "full_name": "Kavindu Perera"},
        )
        assert reg.status_code == 201

        # 2. Search + filter
        search = await client.get("/api/v1/competitions?q=Chemistry&category=academic&status=open")
        assert search.status_code == 200
        items = search.json()["items"]
        assert len(items) >= 1
        target = items[0]

        # 3. Open detail + ICS + eligibility check
        detail = await client.get(f"/api/v1/competitions/{target['slug']}")
        assert detail.status_code == 200
        assert len(detail.json()["provenance"]) >= 1

        ics = await client.get(f"/api/v1/competitions/{target['slug']}/ics")
        assert ics.status_code == 200
        assert "BEGIN:VCALENDAR" in ics.text

        # 4. Save competition
        save = await client.post("/api/v1/users/me/saved", json={"competition_id": target["id"]})
        assert save.status_code == 201

        # 5. Dispatch reminders (COSL 2027 closes 2026-12-14 -> within 7 days of 2026-12-11!)
        sim_now = datetime(2026, 12, 11, 6, 0, 0, tzinfo=timezone.utc)
        sent = await dispatch_deadline_reminders(db_session, now=sim_now, respect_quiet_hours=False)
        await db_session.commit()
        assert sent >= 1
        assert len(handler.messages) >= 1
        assert "student@uom.lk" in handler.messages[0]
        assert "One-click unsubscribe" in handler.messages[0] or "Unsubscribe" in handler.messages[0]
    finally:
        controller.stop()
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_e2e_submit_poster_extract_admin_approve_appears_in_discover(client):
    """End-to-end (§16): submit poster -> extraction -> admin approves -> appears in Discover."""
    # Generate valid PNG poster image in memory
    buf = io.BytesIO()
    Image.new("RGB", (400, 400), color=(20, 30, 80)).save(buf, format="PNG")
    buf.seek(0)

    future_day = (datetime.now(timezone.utc) + timedelta(days=20)).strftime("%Y-%m-%d")
    poster_text = (
        f"Peradeniya Robotics Innovation Hackathon 2027\n"
        f"Organized by University of Peradeniya Engineering Society.\n"
        f"Open to Sri Lankan university undergraduates.\n"
        f"Prize pool: Rs. 350,000.\n"
        f"Registration deadline: {future_day}.\n"
        f"Register at https://www.pdn.ac.lk/robotics-hack-2027"
    )

    sub_resp = await client.post(
        "/api/v1/submissions/poster",
        files={"poster": ("poster.png", buf.getvalue(), "image/png")},
        data={"poster_text": poster_text, "source_url": "https://www.pdn.ac.lk/robotics-hack-2027"},
    )
    assert sub_resp.status_code == 201
    sub_data = sub_resp.json()
    task_id = sub_data["review_task_id"]
    assert sub_data["extracted_preview"]["title"] == "Peradeniya Robotics Innovation Hackathon 2027"

    # Login as seeded admin
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@competex.lk", "password": "CompetexAdmin!2026"},
    )
    assert login.status_code == 200

    # Approve review task
    decide = await client.post(
        f"/api/v1/admin/review-tasks/{task_id}/decide",
        json={"decision": "approve", "verification_level": "source_confirmed", "reviewer_notes": "Verified poster details"},
    )
    assert decide.status_code == 200
    slug = decide.json()["competition_slug"]
    assert slug is not None

    # Appears in public Discover feed!
    disc = await client.get("/api/v1/competitions?q=Peradeniya Robotics Innovation")
    assert disc.status_code == 200
    slugs = [i["slug"] for i in disc.json()["items"]]
    assert slug in slugs
