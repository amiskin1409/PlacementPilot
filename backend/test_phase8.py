"""Phase 8: provider-independent opportunity foundation.

These tests never touch the network. They use an isolated in-memory database and
the synthetic Phase 4 résumé fixture.
"""
import sys
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from backend import opportunities
from backend.test_phase4 import RESUME, JAVA


def sample(**overrides):
    raw = {
        "company": "Sample Analytics",
        "title": "Backend Engineering Intern",
        "role": "Backend Engineering Intern",
        "location": "Remote",
        "description": "Build REST APIs with Python and SQL. This is a synthetic sample.",
        "required_skills": ["Python", "SQL", "REST APIs"],
        "preferred_skills": ["Docker"],
        "apply_url": "https://example.com/careers/backend-intern",
        "source": "Sample data",
    }
    raw.update(overrides)
    return opportunities.normalise(raw, provider="fixture", synthetic=True)


def test_normalisation_missing_fields_and_labels():
    full = sample(employment_type="intern", deadline="2099-01-31")
    assert full["title"] == "Backend Engineering Intern"
    assert full["employment_type"] == "internship"
    assert full["work_mode"] == "remote"
    assert full["verification"] == "synthetic" and full["synthetic"] is True
    assert full["required_skills"] == ["Python", "SQL", "REST APIs"]
    assert full["preferred_skills"] == ["Docker"]
    assert full["status"] == "unknown"
    assert full["retrieved"] == date.today().isoformat()

    sparse = opportunities.normalise({"company": "X", "title": "Trainee"}, provider="manual", owner="owner")
    assert sparse["location"] == "Not specified"
    assert sparse["employment_type"] == "unknown"
    assert sparse["work_mode"] == "unknown"
    assert sparse["deadline"] is None and sparse["apply_url"] == ""
    assert sparse["verification"] == "user-imported" and sparse["synthetic"] is False
    assert sparse["salary"] == "Not disclosed"


def test_dedupe_provider_url_and_normalised_key():
    first = sample(id="a", external_id="job-1")
    same_provider = sample(id="b", external_id="job-1")
    same_url = sample(id="c", external_id="job-2", apply_url="https://example.com/careers/backend-intern/")
    same_key = sample(id="d", external_id="job-3", apply_url="https://other.example/apply",
                      deadline="2099-01-31")
    same_key_again = sample(id="e", external_id="job-4", apply_url="https://another.example/apply",
                            deadline="2099-01-31")
    distinct_deadline = sample(id="f", external_id="job-5", apply_url="https://third.example/apply",
                               deadline="2098-01-31")
    unique, duplicates = opportunities.dedupe([
        first, same_provider, same_url, same_key, same_key_again, distinct_deadline,
    ])
    assert [job["id"] for job in unique] == ["a", "d", "f"]
    assert {item["reason"] for item in duplicates} == {
        "provider identifier", "canonical application URL", "normalised title, company, location and type",
    }
    assert same_key["deadline"] != distinct_deadline["deadline"]


def test_recommendation_uses_required_and_preferred_without_hiring_claim():
    from backend import evidence, match
    sections = evidence.resume_sections(RESUME)
    profile = {"raw": RESUME, "sections": sections}
    snapshot = match.profile_snapshot(profile)
    job = opportunities.normalise({
        "company": "X", "title": "Java Backend Developer", "role_id": "java-backend",
        "location": "Bengaluru", "required_skills": ["Java", "Spring Boot"],
        "preferred_skills": ["Kubernetes"], "description": "Java services.",
    }, provider="manual", owner="me")
    result = opportunities.recommendation(profile, job, {}, {})
    assert result["required_alignment"] == 100
    assert result["preferred_alignment"] == 0
    assert "Kubernetes" in result["missing_preferred"]
    assert result["eligibility"]["status"] == "unknown"
    assert 0 <= result["score"] <= 100
    alternative = opportunities.recommendation(profile, opportunities.normalise({
        "company": "X", "title": "Backend Developer", "role_id": "java-backend",
        "required_skills": ["Java or Python"], "description": "Java or Python.",
    }, provider="manual", owner="me"), {}, {})
    assert alternative["required_alignment"] == 100
    assert all("probability" not in reason.lower() or "not a probability" in reason.lower()
               for reason in result["reasons"])
    empty = opportunities.recommendation(profile, opportunities.normalise(
        {"company": "Y", "title": "Unknown role", "description": "Nothing listed."},
        provider="manual", owner="me"), {}, {})
    assert empty["required_alignment"] is None
    assert empty["score"] >= 0


def test_preferences_validation_and_location_unknown():
    prefs = opportunities.normalise_preferences({
        "locations": ["Bengaluru", "bengaluru", "Pune"],
        "work_modes": ["remote", "teleport"],
        "employment_types": ["fresher", "wizard"],
        "preferred_role_id": "not-a-role",
        "include_remote": False,
    })
    assert prefs["locations"] == ["Bengaluru", "Pune"]
    assert prefs["work_modes"] == ["remote"]
    assert prefs["employment_types"] == ["fresher"]
    assert prefs["preferred_role_id"] == ""
    assert prefs["include_remote"] is False
    missing = opportunities.normalise({"company": "X", "title": "Role", "description": "d"},
                                      provider="manual", owner="me")
    assert opportunities._location_match(missing, prefs) == "unknown"
    assert opportunities._employment_match(missing, prefs) == "unknown"


@pytest.fixture
def client(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool
    from backend import db, main
    isolated = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    from collections import OrderedDict
    monkeypatch.setattr(main, "_auth_attempts", OrderedDict())
    original = db.engine
    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("backend") and getattr(module, "engine", None) is original:
            monkeypatch.setattr(module, "engine", isolated)
    db.migrate()
    with TestClient(main.app) as api:
        assert api.post("/api/auth/register", json={
            "email": "phase8@example.invalid", "password": "Synthetic-Only-4827",
        }).is_success
        response = api.post("/api/upload", files={"file": ("fixture.txt", RESUME, "text/plain")})
        assert response.is_success and api.put("/api/profile", json=response.json()).is_success
        yield api
    isolated.dispose()


def check(response):
    assert response.is_success, (response.status_code, response.text)
    return response.json()


def test_list_is_labelled_and_filters_work(client):
    listing = check(client.get("/api/jobs?sort=fit&min_fit=0"))
    assert listing["total"] >= 5
    assert listing["synthetic_count"] == listing["total"]
    assert all(job["synthetic"] and job["verification"] == "synthetic" for job in listing["jobs"])
    assert all(0 <= job["match"]["score"] <= 100 for job in listing["jobs"])
    recommended = check(client.get("/api/jobs?sort=recommend"))
    scores = [job["match"]["score"] for job in recommended["jobs"]]
    assert scores == sorted(scores, reverse=True)
    remote = check(client.get("/api/jobs?remote=true"))
    assert all(job["work_mode"] == "remote" for job in remote["jobs"])
    internships = check(client.get("/api/jobs?employment_type=internship"))
    assert all(job["employment_type"] == "internship" for job in internships["jobs"])
    bengaluru = check(client.get("/api/jobs?location=Bengaluru"))
    assert all("bengaluru" in job["location"].casefold() for job in bengaluru["jobs"])


def test_preferences_round_trip(client):
    saved = check(client.put("/api/jobs/preferences", json={
        "locations": ["Bengaluru"], "work_modes": ["hybrid"],
        "employment_types": ["fresher", "entry-level"], "include_remote": True,
    }))
    assert saved["locations"] == ["Bengaluru"]
    assert check(client.get("/api/jobs/preferences")) == saved
    listing = check(client.get("/api/jobs"))
    assert listing["preferences"] == saved


def test_manual_import_preview_dedupe_and_analysis(client):
    preview = check(client.post("/api/jobs/import/preview", json={
        "description": "Required: Python, SQL\nPreferred: Docker\nCompany: Sample.",
    }))
    assert preview["required"] and "Python" in preview["required"]
    body = {
        "company": "Sample Robotics", "title": "Junior Backend Engineer",
        "description": "Required: Python, SQL\nPreferred: Docker\nBuild services.\nMinimum CGPA of 7.0.",
        "location": "Remote", "apply_url": "https://example.com/jobs/42",
        "deadline": (date.today() + timedelta(days=20)).isoformat(),
        "employment_type": "fresher",
    }
    first = check(client.post("/api/jobs/import", json=body))
    assert first["duplicate"] is False and first["verification"] == "user-imported"
    assert first["match"]["eligibility"]["status"] == "meets"
    assert first["synthetic"] is False
    assert first["required_skills"] and first["match"]["required_alignment"] > 0
    second = check(client.post("/api/jobs/import", json=body))
    assert second["duplicate"] is True and second["id"] == first["id"]

    mine = check(client.get("/api/jobs?mine=true"))
    assert [job["id"] for job in mine["jobs"]] == [first["id"]]
    assert mine["imported_count"] == 1

    saved = check(client.post(f"/api/jobs/{first['id']}/save"))
    assert saved["saved"] is True
    assert any(job["id"] == first["id"] for job in check(client.get("/api/jobs?saved_only=true"))["jobs"])

    created = check(client.post(f"/api/jobs/{first['id']}/analysis"))
    assert created["job_id"] == first["id"] and created["id"]
    analysis = check(client.get(f"/api/analyses/{created['id']}"))
    assert analysis["notice"] == body["description"]
    assert analysis["target"]["eligibility"] and body["deadline"] in analysis["target"]["deadlines"]
    assert analysis["sections"] == check(client.get("/api/workspace"))["profile"]["sections"]

    check(client.delete(f"/api/jobs/{first['id']}"))
    assert check(client.get("/api/jobs?mine=true"))["jobs"] == []
    assert client.get(f"/api/jobs/{first['id']}").status_code == 404


def test_invalid_url_deadline_and_no_network(client):
    base = {"company": "X", "title": "Role", "description": "Required: Python. Build APIs."}
    assert client.post("/api/jobs/import", json={**base, "apply_url": "javascript:alert(1)"}).status_code == 422
    assert client.post("/api/jobs/import", json={**base, "apply_url": "not a url"}).status_code == 422
    assert client.post("/api/jobs/import", json={**base, "deadline": "31/01/2027"}).status_code == 422
    assert client.post("/api/jobs/import", json={**base, "description": "short"}).status_code == 422
    status = check(client.get("/api/jobs"))["live"]
    assert status["enabled"] is False
    assert client.post("/api/jobs/refresh", json={"role_id": "software-engineer"}).status_code == 422


def test_user_isolation(client):
    first = check(client.post("/api/jobs/import", json={
        "company": "Private Co", "title": "Private Role", "location": "Pune",
        "description": "Required: Python, SQL. A user-owned sample only.",
        "apply_url": "https://example.com/private/1",
    }))
    check(client.post("/api/logout"))
    check(client.post("/api/auth/register", json={
        "email": "phase8-second@example.invalid", "password": "Synthetic-Only-4827",
    }))
    assert check(client.get("/api/jobs?mine=true"))["jobs"] == []
    assert client.get(f"/api/jobs/{first['id']}").status_code == 404
    assert client.post(f"/api/jobs/{first['id']}/save").status_code == 404
    assert client.delete(f"/api/jobs/{first['id']}").status_code == 404
    assert client.post(f"/api/jobs/{first['id']}/analysis").status_code == 404


def test_reviewed_empty_required_group_survives_import(client):
    imported = check(client.post("/api/jobs/import",json={"company":"Lab","title":"Trainee","description":
        "Required: Java. Preferred: Git.", "required":[], "preferred":["Git"]}))
    assert imported["required_skills"] == [] and imported["match"]["required_alignment"] is None
