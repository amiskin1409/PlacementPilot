"""Phase 15E.1 regression tests: Lever, Ashby, multi-board resilience, source filters, and security."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from backend import db, job_sources, main, opportunities


def _make_client(tmp_path: Path) -> TestClient:
    db_url = "sqlite:///" + (tmp_path / "p15e1.db").as_posix()
    os.environ["DATABASE_URL"] = db_url
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    isolated = create_engine(db_url, connect_args={"check_same_thread": False})
    original = db.engine
    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("backend") and getattr(module, "engine", None) is original:
            setattr(module, "engine", isolated)
    db.migrate()
    return TestClient(main.app)


def _auth_and_profile(client: TestClient, email: str = "p15e1@example.invalid") -> None:
    assert client.post("/api/auth/register", json={"email": email, "password": "Synthetic-Pass-15E1"}).is_success
    resume = (
        "Ananya Rao\nBengaluru, India | ananya@example.invalid\n"
        "EDUCATION\nB.Tech Computer Science, 2026\n"
        "SKILLS\nPython, FastAPI, SQL, React, Docker, Git\n"
        "PROJECTS\nCampus Portal\n- Built REST APIs with Python, FastAPI, SQL, and React.\n"
    )
    up = client.post("/api/upload", files={"file": ("resume.txt", resume.encode(), "text/plain")}).json()
    assert client.put("/api/profile", json=up).is_success


def test_lever_and_ashby_normalization_and_filters(tmp_path, monkeypatch):
    job_sources._PROVIDER_COOLDOWN.clear()
    monkeypatch.setenv("JOBS_PROVIDER", "lever,ashby")
    monkeypatch.setenv("JOBS_LEVER_BOARDS", "acme-in")
    monkeypatch.setenv("JOBS_ASHBY_BOARDS", "beta-ai")

    lever_payload = [
        {
            "id": "lev-1",
            "text": "Backend Engineer Intern",
            "categories": {"location": "Bangalore, India", "commitment": "Internship"},
            "workplaceType": "hybrid",
            "descriptionPlain": "Build Python and FastAPI microservices with SQL.",
            "hostedUrl": "https://jobs.lever.co/acme-in/lev-1?utm_source=test",
            "createdAt": 1765000000000,
        }
    ]
    ashby_payload = {
        "apiVersion": "1",
        "jobs": [
            {
                "id": "ash-1",
                "title": "Software Engineer",
                "location": "Mysore, India",
                "isListed": True,
                "isRemote": False,
                "workplaceType": "OnSite",
                "employmentType": "FullTime",
                "descriptionPlain": "Work with Python, React, and Docker.",
                "applyUrl": "https://jobs.ashbyhq.com/beta-ai/ash-1/application",
                "publishedAt": "2026-12-10T10:00:00.000+00:00",
                "compensation": {"scrapeableCompensationSalarySummary": "INR 14-18 LPA"},
            },
            {
                "id": "ash-hidden",
                "title": "Unlisted Role",
                "location": "Bengaluru",
                "isListed": False,
                "applyUrl": "https://jobs.ashbyhq.com/beta-ai/ash-hidden",
            },
        ],
    }

    def fake_get(url, **kwargs):
        req = httpx.Request("GET", url)
        if "api.lever.co" in url:
            return httpx.Response(200, json=lever_payload, request=req)
        if "api.ashbyhq.com" in url:
            return httpx.Response(200, json=ashby_payload, request=req)
        raise AssertionError(f"Unexpected URL: {url}")

    with patch("backend.job_sources.httpx.get", side_effect=fake_get):
        with _make_client(tmp_path) as client:
            _auth_and_profile(client)
            ref = client.post("/api/jobs/refresh", json={"role_id": "software-engineer", "location": ""})
            assert ref.status_code == 200, ref.text
            body = ref.json()
            assert body["fetched"] == 2
            assert set(body["providers"]) == {"lever", "ashby"}
            assert body["errors"] == []

            live_only = client.get("/api/jobs?live=true&source_kind=live").json()
            titles = {j["title"]: j for j in live_only["jobs"]}
            assert "Backend Engineer Intern" in titles
            assert "Software Engineer" in titles
            assert "Unlisted Role" not in titles
            assert titles["Backend Engineer Intern"]["location"] == "Bengaluru, India"
            assert titles["Backend Engineer Intern"]["employment_type"] == "internship"
            assert titles["Software Engineer"]["location"] == "Mysuru, India"
            assert titles["Software Engineer"]["salary"] == "INR 14-18 LPA"

            # Sample filter excludes live; cached includes live
            sample_only = client.get("/api/jobs?live=true&source_kind=sample").json()
            assert all(j["synthetic"] for j in sample_only["jobs"])


def test_partial_provider_failure_keeps_working_provider_and_preserves_cache(tmp_path, monkeypatch):
    job_sources._PROVIDER_COOLDOWN.clear()
    monkeypatch.setenv("JOBS_PROVIDER", "lever,ashby")
    monkeypatch.setenv("JOBS_LEVER_BOARDS", "failing-board")
    monkeypatch.setenv("JOBS_ASHBY_BOARDS", "working-board")

    ashby_payload = {
        "apiVersion": "1",
        "jobs": [
            {
                "id": "ash-ok",
                "title": "Graduate Engineer",
                "location": "Cochin, India",
                "isListed": True,
                "employmentType": "FullTime",
                "descriptionPlain": "Python and SQL graduate role.",
                "applyUrl": "https://jobs.ashbyhq.com/working-board/ash-ok",
                "publishedAt": "2026-12-12T00:00:00Z",
            }
        ],
    }

    def fake_get(url, **kwargs):
        req = httpx.Request("GET", url)
        if "api.lever.co" in url:
            return httpx.Response(429, headers={"Retry-After": "30"}, request=req)
        return httpx.Response(200, json=ashby_payload, request=req)

    with patch("backend.job_sources.httpx.get", side_effect=fake_get):
        with _make_client(tmp_path) as client:
            _auth_and_profile(client, "p15e1-partial@example.invalid")
            ref = client.post("/api/jobs/refresh", json={"role_id": "software-engineer", "location": ""})
            assert ref.status_code == 200
            data = ref.json()
            assert data["fetched"] == 1
            assert data["providers"] == ["ashby"]
            assert len(data["errors"]) == 1
            assert data["errors"][0]["provider"] == "lever"
            assert data["errors"][0]["code"] == "quota_exhausted"

            # Kochi alias normalized
            res = client.get("/api/jobs?live=true&source_kind=live").json()
            assert any(j["location"] == "Kochi, India" for j in res["jobs"])


def test_unapproved_host_blocked_and_cooldown_enforced():
    job_sources._PROVIDER_COOLDOWN.clear()
    with pytest.raises(job_sources.JobProviderError) as exc:
        job_sources._safe_provider_url("https://evil.example.com/jobs")
    assert exc.value.code == "unapproved_host"

    job_sources._PROVIDER_COOLDOWN["lever"] = time.monotonic() + 30
    with pytest.raises(job_sources.JobProviderError) as cooldown_exc:
        job_sources._check_cooldown("lever")
    assert cooldown_exc.value.code == "quota_exhausted"
    job_sources._PROVIDER_COOLDOWN.clear()
