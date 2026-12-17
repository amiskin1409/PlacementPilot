"""Phase 15B: real job discovery (Greenhouse + existing providers), India normalization,
matching explanation, preparation recommendations, lifecycle, and error handling.

All tests use synthetic fixtures and mocked HTTP responses; no live network calls.
"""
from __future__ import annotations

import json
import sys
import time
from collections import OrderedDict
from datetime import date, timedelta
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import job_sources, opportunities
from backend.test_phase4 import RESUME


def _mock_response(status_code: int, payload=None, *, headers: dict | None = None, text: str | None = None):
    req = httpx.Request("GET", "https://example.invalid/jobs")
    if text is not None:
        return httpx.Response(status_code, text=text, headers=headers or {}, request=req)
    return httpx.Response(status_code, json=payload, headers=headers or {}, request=req)


def test_providers_disabled_by_default(monkeypatch):
    for var in ("JOBS_PROVIDER", "JOBS_API_KEY", "JOBS_APP_KEY", "JOBS_APP_ID", "JOBS_GREENHOUSE_BOARD", "JOBS_BOARD_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    status = job_sources.status()
    assert status["enabled"] is False
    assert status["provider"] is None
    assert job_sources.fetch("Software Engineer", "software-engineer") == []


def test_greenhouse_adapter_mocked_and_attribution(monkeypatch):
    monkeypatch.setenv("JOBS_PROVIDER", "greenhouse")
    monkeypatch.setenv("JOBS_GREENHOUSE_BOARD", "acme-india")
    monkeypatch.setenv("JOBS_GREENHOUSE_COMPANY", "Acme India")

    payload = {
        "jobs": [
            {
                "id": 9001,
                "title": "Graduate Software Engineer",
                "absolute_url": "https://boards.greenhouse.io/acme-india/jobs/9001?utm_source=test",
                "location": {"name": "Bangalore, Karnataka, India"},
                "updated_at": "2026-12-10T09:30:00Z",
                "content": "<p>Build backend services with Python, SQL, and Docker. Freshers &amp; 2026 graduates welcome.</p>",
            },
            {
                "id": 9002,
                "title": "Malformed Link Role",
                "absolute_url": "javascript:alert(1)",
                "location": {"name": "Bengaluru"},
                "content": "<p>Should be dropped due to unsafe URL.</p>",
            },
        ]
    }
    with patch("httpx.get", return_value=_mock_response(200, payload)) as mock_get:
        items = job_sources.fetch("Software Engineer", "software-engineer", location="Bengaluru")
    assert mock_get.called
    assert len(items) == 1
    job = items[0]
    assert job["provider"] == "greenhouse"
    assert job["source"] == "Greenhouse (Acme India)"
    assert job["verified"] is True
    assert job["live"] is True
    assert job["location"] == "Bengaluru, Karnataka, India"
    assert job["apply_url"] == "https://boards.greenhouse.io/acme-india/jobs/9001"
    assert "Python" in job["skills"] and "SQL" in job["skills"]

    normalised = opportunities.normalise(job, provider="greenhouse")
    assert normalised["employment_type"] == "graduate"
    assert normalised["status"] == "open"


def test_location_normalization_bengaluru_bangalore_and_remote_eligibility():
    assert opportunities.normalize_location("Bangalore, Karnataka") == "Bengaluru, Karnataka"
    assert opportunities.location_matches("Bangalore, India", "Bengaluru") is True
    assert opportunities.location_matches("Bengaluru", "Bangalore") is True

    india_remote = opportunities.normalise({
        "company": "FinTech", "title": "Backend Intern",
        "location": "Remote - India", "description": "Work from anywhere in India. Python, SQL.",
    }, provider="manual", owner="u1")
    assert india_remote["work_mode"] == "remote"
    assert india_remote["remote_eligibility"]["scope"] == "india"
    assert india_remote["remote_eligibility"]["india_eligible"] is True

    us_remote = opportunities.normalise({
        "company": "US Corp", "title": "Junior Engineer",
        "location": "Remote", "description": "US only. Must be authorized to work in the US.",
    }, provider="manual", owner="u1")
    assert us_remote["remote_eligibility"]["scope"] == "restricted"
    assert us_remote["remote_eligibility"]["india_eligible"] is False

    unknown_remote = opportunities.normalise({
        "company": "Global Co", "title": "Software Engineer",
        "location": "Remote", "description": "Build web apps with React and TypeScript.",
    }, provider="manual", owner="u1")
    assert unknown_remote["remote_eligibility"]["scope"] == "unknown"
    assert unknown_remote["remote_eligibility"]["india_eligible"] is None


def test_dedupe_normalizes_bangalore_bengaluru():
    a = opportunities.normalise({
        "id": "j1", "company": "Acme", "title": "Backend Engineer",
        "location": "Bengaluru", "employment_type": "fresher", "deadline": "2099-05-01",
    }, provider="manual", owner="u1")
    b = opportunities.normalise({
        "id": "j2", "company": "Acme", "title": "Backend Engineer",
        "location": "Bangalore", "employment_type": "fresher", "deadline": "2099-05-01",
    }, provider="manual", owner="u1")
    unique, dupes = opportunities.dedupe([a, b])
    assert len(unique) == 1
    assert len(dupes) == 1


def test_dedupe_preserves_distinct_requisitions_and_merges_duplicates():
    req1 = opportunities.normalise({
        "id": "gh-101", "external_id": "101", "company": "Acme", "title": "Software Engineer",
        "location": "Bengaluru", "employment_type": "fresher",
        "apply_url": "https://boards.greenhouse.io/acme/jobs/101",
    }, provider="greenhouse")
    req2 = opportunities.normalise({
        "id": "gh-102", "external_id": "102", "company": "Acme", "title": "Software Engineer",
        "location": "Bangalore", "employment_type": "fresher",
        "apply_url": "https://boards.greenhouse.io/acme/jobs/102",
    }, provider="greenhouse")
    same_id = opportunities.normalise({
        "id": "gh-101-dup", "external_id": "101", "company": "Acme", "title": "Software Engineer",
        "location": "Bengaluru", "employment_type": "fresher",
        "apply_url": "https://boards.greenhouse.io/acme/jobs/999",
    }, provider="greenhouse")
    same_url = opportunities.normalise({
        "id": "gh-102-url", "external_id": "999", "company": "Acme", "title": "Software Engineer",
        "location": "Bengaluru", "employment_type": "fresher",
        "apply_url": "https://boards.greenhouse.io/acme/jobs/102/",
    }, provider="greenhouse")
    unique, dupes = opportunities.dedupe([req1, req2, same_id, same_url])
    assert [j["id"] for j in unique] == ["gh-101", "gh-102"]
    assert {d["reason"] for d in dupes} == {"provider identifier", "canonical application URL"}


def test_provider_errors_timeout_quota_and_invalid_json(monkeypatch):
    monkeypatch.setenv("JOBS_PROVIDER", "greenhouse")
    monkeypatch.setenv("JOBS_GREENHOUSE_BOARD", "acme")

    with patch("httpx.get", return_value=_mock_response(429, {"error": "rate limit"}, headers={"Retry-After": "60"})):
        with pytest.raises(job_sources.JobProviderError) as exc_info:
            job_sources.fetch("Software Engineer", "software-engineer")
        assert exc_info.value.code == "quota_exhausted"
        assert exc_info.value.status_code == 429
        assert exc_info.value.retry_after == 60

    with patch("httpx.get", side_effect=httpx.ReadTimeout("timed out")):
        with pytest.raises(job_sources.JobProviderError) as exc_info:
            job_sources.fetch("Software Engineer", "software-engineer")
        assert exc_info.value.code == "timeout"
        assert exc_info.value.status_code == 504

    with patch("httpx.get", return_value=_mock_response(200, text="<html>not json</html>")):
        with pytest.raises(job_sources.JobProviderError) as exc_info:
            job_sources.fetch("Software Engineer", "software-engineer")
        assert exc_info.value.code == "invalid_response"
        assert exc_info.value.status_code == 502


@pytest.fixture
def client(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool
    from backend import db, main

    isolated = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    monkeypatch.setattr(main, "_auth_attempts", OrderedDict())
    original = db.engine
    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("backend") and getattr(module, "engine", None) is original:
            monkeypatch.setattr(module, "engine", isolated)
    db.migrate()
    with TestClient(main.app) as api:
        assert api.post("/api/auth/register", json={
            "email": "phase15b@example.invalid", "password": "Synthetic-Only-15B",
        }).is_success
        res = api.post("/api/upload", files={"file": ("fixture.txt", RESUME, "text/plain")})
        assert res.is_success and api.put("/api/profile", json=res.json()).is_success
        yield api
    isolated.dispose()


def test_lifecycle_refresh_expiry_prep_and_tracker_persistence(client, monkeypatch):
    monkeypatch.setenv("JOBS_PROVIDER", "greenhouse")
    monkeypatch.setenv("JOBS_GREENHOUSE_BOARD", "pilot-board")
    monkeypatch.setenv("JOBS_GREENHOUSE_COMPANY", "Pilot Corp")

    # 1. Refresh from mocked Greenhouse board
    gh_payload = {
        "jobs": [
            {
                "id": 101,
                "title": "Junior Backend Engineer",
                "absolute_url": "https://boards.greenhouse.io/pilot-board/jobs/101",
                "location": {"name": "Bangalore"},
                "updated_at": "2026-12-12T10:00:00Z",
                "content": "Required: Python, SQL, Kubernetes. Entry level role in Bangalore.",
            }
        ]
    }
    with patch("httpx.get", return_value=_mock_response(200, gh_payload)):
        refreshed = client.post("/api/jobs/refresh", json={"role_id": "software-engineer", "location": ""})
    assert refreshed.status_code == 200
    assert refreshed.json()["fetched"] == 1
    assert refreshed.json()["last_refreshed"] is not None

    # 2. Filter by Bengaluru matches Bangalore, check match explanation & prep activities
    listed = client.get("/api/jobs?live=true&location=Bengaluru").json()
    assert listed["live"]["last_refreshed"] is not None
    assert listed["live"]["stale"] is False
    live_jobs = [j for j in listed["jobs"] if j["provider"] == "greenhouse"]
    assert len(live_jobs) == 1
    job = live_jobs[0]
    assert job["match"]["explanation"]["summary"]
    assert len(job["match"]["prep_activities"]) >= 1

    # 3. Save & add to tracker
    assert client.post(f"/api/jobs/{job['id']}/save").json()["saved"] is True
    tracked = client.post("/api/tracker", json={"job_id": job["id"], "status": "applied"}).json()
    assert tracked["company"] == "Pilot Corp"
    assert tracked["status"] == "applied"

    # 4. Provider failure (429 quota exhausted) preserves cached & saved jobs
    with patch("httpx.get", return_value=_mock_response(429, {"error": "quota"})):
        failed = client.post("/api/jobs/refresh", json={"role_id": "software-engineer", "location": ""})
    assert failed.status_code == 429
    still_saved = client.get("/api/jobs?saved_only=true").json()
    assert any(j["id"] == job["id"] for j in still_saved["jobs"])

    # 5. Expired manual job is suppressed from default list, but preserved in saved_only and tracker
    past_deadline = (date.today() - timedelta(days=5)).isoformat()
    expired = client.post("/api/jobs/import", json={
        "company": "Old Co",
        "title": "Fresher QA",
        "description": "Required: Python, SQL. Fresher role.",
        "location": "Pune",
        "apply_url": "https://example.com/old-qa",
        "deadline": past_deadline,
        "employment_type": "fresher",
    }).json()
    assert expired["status"] == "expired"
    client.post(f"/api/jobs/{expired['id']}/save")
    client.post("/api/tracker", json={"job_id": expired["id"], "status": "saved"})

    default_list = client.get("/api/jobs").json()
    assert all(j["id"] != expired["id"] for j in default_list["jobs"])

    saved_list = client.get("/api/jobs?saved_only=true").json()
    assert any(j["id"] == expired["id"] and j["status"] == "expired" for j in saved_list["jobs"])

    tracker_items = client.get("/api/tracker").json()["items"]
    assert any(item["job"] == expired["id"] for item in tracker_items)
