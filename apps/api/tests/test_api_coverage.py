import pytest


@pytest.mark.asyncio
async def test_public_endpoints_stats_categories_geo_search_and_eligibility(client):
    health = await client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    ready = await client.get("/ready")
    assert ready.status_code == 200

    stats = await client.get("/api/v1/stats")
    assert stats.status_code == 200
    sdata = stats.json()
    assert sdata["total_published"] == 22
    assert sdata["open_now"] >= 10
    assert sdata["verified_sources"] == 61

    cats = await client.get("/api/v1/categories")
    assert cats.status_code == 200
    assert len(cats.json()) == 5

    provs = await client.get("/api/v1/geo/provinces")
    assert provs.status_code == 200
    assert len(provs.json()) == 9

    dists = await client.get("/api/v1/geo/districts")
    assert dists.status_code == 200
    assert len(dists.json()) == 25

    suggest = await client.get("/api/v1/search/suggest?q=SLAIO")
    assert suggest.status_code == 200
    assert suggest.json()["total_matches"] >= 2

    # Eligibility check: A/L science eligible for COSL 2027, Commerce not eligible
    ok_elig = await client.post(
        "/api/v1/eligibility/check",
        json={"competition_slug": "chemistry-olympiad-sri-lanka-cosl-2027", "education_level": "al", "al_stream": "science"},
    )
    assert ok_elig.status_code == 200
    assert ok_elig.json()["eligible"] is True

    no_elig = await client.post(
        "/api/v1/eligibility/check",
        json={"competition_slug": "chemistry-olympiad-sri-lanka-cosl-2027", "education_level": "al", "al_stream": "commerce"},
    )
    assert no_elig.status_code == 200
    assert no_elig.json()["eligible"] is False

    # Newsletter subscribe + one-click unsubscribe
    sub = await client.post(
        "/api/v1/newsletter/subscribe",
        json={"email": "alerts@sliit.lk", "preferred_categories": ["technology"]},
    )
    assert sub.status_code == 200
    tok = sub.json()["unsubscribe_token"]
    unsub = await client.get(f"/api/v1/newsletter/unsubscribe?token={tok}")
    assert unsub.status_code == 200
    assert unsub.json()["unsubscribed"] is True


@pytest.mark.asyncio
async def test_recommendations_dashboard_and_admin_analytics(client):
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "undergrad@ucsc.lk", "password": "MyPassword!2026", "full_name": "Nethmi Silva"},
    )
    assert reg.status_code == 201

    prof = await client.put(
        "/api/v1/users/me/profile",
        json={
            "education_level": "undergraduate",
            "interest_category_slugs": ["technology", "ai-machine-learning"],
            "province_code": "LK-1",
            "district_code": "LK-11",
            "age": 21,
            "onboarding_completed": True,
        },
    )
    assert prof.status_code == 200

    recs = await client.get("/api/v1/users/me/recommendations")
    assert recs.status_code == 200
    rec_items = recs.json()
    assert len(rec_items) >= 1
    for item in rec_items:
        assert item["is_registration_open"] is True
        assert item["recommendation_reason"]

    dash = await client.get("/api/v1/users/me/dashboard")
    assert dash.status_code == 200
    assert "recommended" in dash.json()

    # Login as admin and check analytics + evals + sources + audit logs
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@competex.lk", "password": "CompetexAdmin!2026"},
    )
    assert login.status_code == 200

    analytics = await client.get("/api/v1/admin/analytics")
    assert analytics.status_code == 200
    assert analytics.json()["totals"]["competitions"] == 22

    sources = await client.get("/api/v1/admin/sources")
    assert sources.status_code == 200
    assert len(sources.json()) == 70

    evals = await client.get("/api/v1/admin/evals/latest")
    assert evals.status_code == 200
    assert evals.json()["macro_f1"] >= 0.90
