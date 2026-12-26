from datetime import datetime, timedelta, timezone

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import SSRFBlockedError, validate_public_url
from app.models import Competition, Organisation
from app.services.text_utils import normalize_title
from workers.collectors.fetcher import RespectfulFetcher
from workers.extraction.extractor import ExtractedField, ExtractionResult, validate_evidence_spans


def test_extraction_drops_field_without_evidence():
    """Hard invariant §8.6: Any extracted field whose evidence_text is not literally in source MUST be dropped."""
    source_text = "MoraXtreme 11.0 is organized by IEEE Student Branch UoM. Register at https://moraxtreme.lk."
    hallucinated = ExtractionResult(
        is_competition=True,
        is_sri_lanka_relevant=True,
        title=ExtractedField(value="MoraXtreme 11.0", evidence_text="MoraXtreme 11.0", confidence=0.95),
        organiser=ExtractedField(value="IEEE Student Branch UoM", evidence_text="IEEE Student Branch UoM", confidence=0.9),
        prize_amount=ExtractedField(value=500000, evidence_text="Rs. 500,000 grand prize", confidence=0.92),
        registration_deadline=ExtractedField(value="2027-02-01T18:29:59+00:00", evidence_text="", confidence=0.8),
        registration_deadline_precision="day",
        registration_url=ExtractedField(value="https://moraxtreme.lk", evidence_text="https://moraxtreme.lk", confidence=0.95),
    )

    validated = validate_evidence_spans(source_text, hallucinated)
    assert validated.title.value == "MoraXtreme 11.0"
    assert validated.organiser.value == "IEEE Student Branch UoM"
    assert validated.registration_url.value == "https://moraxtreme.lk"
    # Hallucinated prize and unbacked deadline MUST be dropped to None
    assert validated.prize_amount.value is None
    assert validated.registration_deadline.value is None
    assert validated.registration_deadline_precision == "unknown"
    assert "prize_amount" in validated.dropped_fields
    assert "registration_deadline" in validated.dropped_fields


@pytest.mark.asyncio
async def test_ssrf_blocks_private_ip_and_redirects():
    """§14 & §16: SSRF guard blocks loopback, private RFC1918, cloud metadata IPs AND redirects to private IPs."""
    for bad_url in (
        "http://127.0.0.1:8000/admin",
        "http://localhost/secret",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/internal",
        "http://192.168.1.1/",
        "http://172.16.0.10/",
        "file:///etc/passwd",
    ):
        with pytest.raises(SSRFBlockedError):
            validate_public_url(bad_url, resolve_dns=False)

    # Test redirect from public IP -> private metadata IP
    def _mock_handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://93.184.216.34/start":
            return httpx.Response(302, headers={"Location": "http://169.254.169.254/latest/meta-data/"})
        return httpx.Response(200, text="should never be reached")

    transport = httpx.MockTransport(_mock_handler)
    fetcher = RespectfulFetcher(resolve_dns=False, min_host_interval=0.0)
    with pytest.raises(SSRFBlockedError):
        await fetcher.fetch("https://93.184.216.34/start", check_robots=False, transport=transport)


@pytest.mark.asyncio
async def test_fixture_data_never_in_production_build(client, db_session: AsyncSession, monkeypatch):
    """Non-negotiable §2.7: Records marked is_fixture=True NEVER render when APP_ENV=production."""
    org = (await db_session.execute(select(Organisation))).scalars().first()
    existing = (await db_session.execute(select(Competition))).scalars().first()

    fixture_comp = Competition(
        slug="synthetic-fixture-only-comp",
        title="Synthetic Fixture Only Competition",
        normalized_title=normalize_title("Synthetic Fixture Only Competition"),
        short_description="Test fixture record that must never appear in production.",
        description="Test fixture record.",
        organiser_id=org.id,
        primary_category_id=existing.primary_category_id,
        eligibility_summary="Test only",
        education_levels=["open"],
        format="online",
        registration_deadline=datetime.now(timezone.utc) + timedelta(days=5),
        registration_deadline_precision="day",
        official_source_url="https://example.invalid/fixture",
        verification_status="source_confirmed",
        featured=True,
        is_published=True,
        is_fixture=True,
    )
    db_session.add(fixture_comp)
    await db_session.commit()

    # Even if ALLOW_FIXTURES=true is misconfigured alongside APP_ENV=production, production MUST block fixtures!
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("ALLOW_FIXTURES", "true")
    get_settings.cache_clear()
    assert get_settings().fixtures_allowed is False

    resp = await client.get("/api/v1/competitions")
    assert resp.status_code == 200
    slugs = [i["slug"] for i in resp.json()["items"]]
    assert "synthetic-fixture-only-comp" not in slugs

    detail_resp = await client.get("/api/v1/competitions/synthetic-fixture-only-comp")
    assert detail_resp.status_code == 404


@pytest.mark.asyncio
async def test_unverified_organisation_cannot_get_verified_badge(client, db_session: AsyncSession):
    """§10 & §13: Creating an organiser account & submitting a competition NEVER grants officially_verified."""
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "club@newuni.lk", "password": "StrongPassword!123", "full_name": "Club Lead", "role": "organiser"},
    )
    assert reg.status_code == 201

    org_resp = await client.post(
        "/api/v1/organiser/organisations",
        json={"name": "New Unverified Coding Club", "org_type": "student_society", "website_url": "https://example.org"},
    )
    assert org_resp.status_code == 201
    org_data = org_resp.json()
    assert org_data["verification_status"] == "unverified"

    comp_resp = await client.post(
        "/api/v1/organiser/competitions",
        json={
            "title": "Club Mini Hackathon 2027",
            "short_description": "A local coding sprint for university students in Sri Lanka.",
            "description": "Full details of our student coding sprint in Colombo for Sri Lankan undergraduates.",
            "organiser_id": org_data["id"],
            "primary_category_slug": "technology",
            "eligibility_summary": "Undergraduates",
            "education_levels": ["undergraduate"],
            "official_source_url": "https://example.org/mini-hack",
        },
    )
    assert comp_resp.status_code == 201
    comp_data = comp_resp.json()
    assert comp_data["verification_status"] == "community_submitted"
    assert comp_data["verification_status"] != "officially_verified"

    # Regular organiser CANNOT call admin verify endpoint (RBAC 403)
    forbid = await client.post(f"/api/v1/admin/organisations/{org_data['id']}/verify")
    assert forbid.status_code == 403
