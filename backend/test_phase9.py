"""Phase 9: assessment catalogue, analytics, gap links and interview prep.

All data is synthetic.  The suite never calls a live AI provider or executes
submitted code.
"""
import json
import random
import sys

import pytest
from fastapi.testclient import TestClient

from backend import assessment, interview_prep
from backend.evidence import DEMO_RESUMES, resume_sections
from backend.test_phase4 import RESUME


def check(response):
    assert response.is_success, (response.status_code, response.text)
    return response.json()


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
            "email": "phase9@example.invalid", "password": "Synthetic-Only-4827",
        }).is_success
        response = api.post("/api/upload", files={"file": ("fixture.txt", RESUME, "text/plain")})
        assert response.is_success and api.put("/api/profile", json=response.json()).is_success
        yield api
    isolated.dispose()


def test_catalogue_is_stable_and_has_metadata():
    catalogue = assessment.catalogue()
    assert catalogue["total"] == len(assessment.bank()) >= 200
    assert set(catalogue["sections"]) == {"aptitude", "core", "technical", "debugging", "coding"}
    topics = {row["topic"] for row in catalogue["topics"]}
    assert {"Percentages", "Java", "SQL joins", "Strings", "Operating systems"} <= topics
    # Case variants must collapse to one display topic.
    assert "Operating Systems" not in topics
    assert "Time and Work" not in topics
    for row in catalogue["topics"]:
        assert row["category"] and row["count"] >= 1
        assert set(row["sections"]) <= set(catalogue["sections"])


def test_pick_respects_kind_topic_difficulty_and_seen():
    rng = random.Random(7)
    quant = assessment.pick(assessment.bank(), role="software-engineer",
                            kind="quantitative", count=8, rng=rng)
    assert quant and all(item["category"] == assessment.QUANT for item in quant)
    easy = assessment.pick(assessment.bank(), role="software-engineer",
                           kind="core", difficulty="easy", count=5, rng=rng)
    assert easy and all(item["difficulty"] == "easy" for item in easy)
    java = assessment.pick(assessment.bank(), role="software-engineer",
                           topics=["Java"], count=5, rng=rng)
    assert java and all("java" in (item["topic"] + item["topic_raw"]).casefold() for item in java)
    seen = {item["id"] for item in assessment.pick(
        assessment.bank(), role="software-engineer", kind="core", count=5, rng=random.Random(1))}
    fresh = assessment.pick(assessment.bank(), role="software-engineer",
                            kind="core", count=5, seen=seen, rng=random.Random(2))
    assert fresh and not ({item["id"] for item in fresh} & seen)


def test_start_filters_and_no_answer_leak(client):
    catalogue = check(client.get("/api/practice/meta?role=software-engineer"))["catalogue"]
    assert catalogue["total"] >= 200
    assert {row["id"] for row in catalogue["kinds"]} >= {"quantitative", "core", "coding", "mixed"}

    attempt = check(client.post("/api/practice/attempts", json={
        "role": "software-engineer", "kind": "quantitative", "count": 6, "duration_min": 10,
    }))
    assert attempt["total"] == 6 and attempt["kind"] == "quantitative"
    assert all(question["category"] == assessment.QUANT for question in attempt["questions"])
    assert all("answer" not in question and "explanation" not in question for question in attempt["questions"])
    assert all({"category", "skill", "type", "estimated_time"} <= set(question) for question in attempt["questions"])
    assert attempt["deadline"] > attempt["started"]

    easy = check(client.post("/api/practice/attempts", json={
        "role": "software-engineer", "kind": "core", "difficulty": "easy", "count": 5, "duration_min": 10,
    }))
    assert all(question["difficulty"] == "easy" for question in easy["questions"])

    topic = check(client.post("/api/practice/attempts", json={
        "role": "software-engineer", "sections": ["technical", "debugging"],
        "topics": ["Java"], "count": 5, "duration_min": 10,
    }))
    assert all("java" in question["topic"].casefold() for question in topic["questions"])

    bad = client.post("/api/practice/attempts", json={
        "role": "software-engineer", "sections": [], "kind": "not-a-kind", "duration_min": 10,
    })
    assert bad.status_code == 422


def test_submit_scores_without_negative_marking(client):
    attempt = check(client.post("/api/practice/attempts", json={
        "role": "software-engineer", "sections": ["aptitude", "core"],
        "per_section": 3, "duration_min": 10,
    }))
    assert attempt["total"] == 6
    answers = {question["id"]: 0 for question in attempt["questions"]}
    result = check(client.post(f"/api/practice/attempts/{attempt['id']}/submit", json={"answers": answers}))
    assert result["status"] == "submitted" and result["total"] == 6
    assert result["score"] == result["correct"]
    assert result["score"] >= 0
    assert result["negative_marking"] is False
    assert "percentile" in result["note"].lower()
    assert all("explanation" in row and "correct" in row for row in result["review"])
    # Re-submitting returns the stored result rather than rescoring.
    assert check(client.post(f"/api/practice/attempts/{attempt['id']}/submit",
                             json={"answers": {}}))["percent"] == result["percent"]
    # The stored result is served only after submission.
    stored = check(client.get(f"/api/practice/attempts/{attempt['id']}"))
    assert stored["status"] == "submitted" and stored["review"]


def test_analytics_and_gap_links(client):
    first = check(client.post("/api/practice/attempts", json={
        "role": "software-engineer", "kind": "mixed", "count": 8, "duration_min": 10,
    }))
    check(client.post(f"/api/practice/attempts/{first['id']}/submit", json={
        "answers": {question["id"]: 0 for question in first["questions"]},
    }))
    analytics = check(client.get("/api/practice/analytics?role=software-engineer"))
    assert analytics["attempts"] >= 1 and analytics["submitted"] >= 1
    assert 0 <= analytics["average"] <= 100
    assert analytics["diagnostics"]["visible_questions"] >= 200
    assert "percentile" in analytics["note"].lower() or "not hiring" in analytics["note"].lower()
    assert isinstance(analytics["weak_topics"], list)
    assert all(set(row) >= {"topic", "correct", "total", "percent"} for row in analytics["topics"])

    gaps = check(client.get("/api/practice/gaps?role=software-engineer"))
    assert gaps["gaps"]
    for row in gaps["gaps"]:
        assert row["available"] >= 1 and row["topics"] and row["sections"]
        assert row["priority"] in {"required", "preferred"}
        assert "does not add" in row["reason"]
    assert "not add evidence" in gaps["note"] or "does not add" in gaps["note"]


def test_attempts_are_user_scoped(client):
    attempt = check(client.post("/api/practice/attempts", json={
        "role": "software-engineer", "kind": "verbal", "count": 3, "duration_min": 5,
    }))
    check(client.post("/api/logout"))
    check(client.post("/api/auth/register", json={
        "email": "phase9-second@example.invalid", "password": "Synthetic-Only-4827",
    }))
    assert client.get(f"/api/practice/attempts/{attempt['id']}").status_code == 404
    assert client.post(f"/api/practice/attempts/{attempt['id']}/submit",
                       json={"answers": {}}).status_code == 404
    assert check(client.get("/api/practice/attempts")) == []


def test_interview_prep_is_grounded_and_falls_back(monkeypatch):
    profile = {"raw": DEMO_RESUMES[0], "sections": resume_sections(DEMO_RESUMES[0])}
    prepared = interview_prep.prepare(profile, "software-engineer")
    assert prepared["behavioural"] and prepared["role_specific"]
    assert prepared["ai"] == {
        "enabled": False, "used": False,
        "note": "The optional provider can only re-order these local questions; "
                "it cannot add projects or claims.",
    }
    assert prepared["prep_questions"] == [row["question"] for row in prepared["questions"]]
    project_titles = {row["project"] for row in prepared["resume_based"] if row["project"]}
    assert project_titles <= {"your project"}
    assert all("Untitled project" not in row["question"] for row in prepared["resume_based"])
    assert all(row["kind"] in {"behavioural", "role", "resume", "gap"} for row in prepared["questions"])

    # An absent provider keeps the deterministic list.
    monkeypatch.setattr(interview_prep, "settings", lambda: {"enabled": False})
    assert interview_prep.prepare(profile, "software-engineer")["ai"]["used"] is False

    # A provider can only re-order indices; unknown indices and new text are ignored.
    monkeypatch.setattr(interview_prep, "settings", lambda: {"enabled": True})
    monkeypatch.setattr(interview_prep, "chat_json", lambda *a, **k: {"order": [2, 99, 0, "x", 2]})
    assert not interview_prep.prepare(profile, "software-engineer")["ai"]["used"]
    monkeypatch.setattr(interview_prep, "chat_json", lambda *a, **k: {"order": [2, 0]})
    reordered = interview_prep.prepare(profile, "software-engineer")
    assert reordered["ai"]["used"] is True
    assert reordered["questions"][0]["question"] == prepared["questions"][2]["question"]
    assert len(reordered["questions"]) == len(prepared["questions"])
    assert {row["question"] for row in reordered["questions"]} == {row["question"] for row in prepared["questions"]}


def test_interview_api_returns_grouped_prep(client):
    payload = check(client.get("/api/interview?role=software-engineer"))
    assert payload["checklist"] and payload["prep_questions"]
    assert payload["behavioural"] and payload["role_specific"]
    assert payload["platform"].startswith("https://www.incruit.online")
    assert payload["ai"]["enabled"] is False


def test_expired_grade_uses_only_pre_deadline_selections(client, monkeypatch):
    from backend.routes import practice
    attempt = check(client.post("/api/practice/attempts", json={"kind":"mixed","count":2}))
    path = "/api/practice/attempts/" + attempt["id"]
    first, second = [q["id"] for q in attempt["questions"]]
    keys = {q["id"]:q["answer"] for q in practice.BANK}
    assert client.put(path + "/answers",json={"answers":{first:keys[first]}}).is_success
    from types import SimpleNamespace
    monkeypatch.setattr(practice, "time", SimpleNamespace(time=lambda:attempt["deadline"]+1))
    answers = {"answers":{first:keys[first], second:keys[second]}}
    assert client.put(path + "/answers",json=answers).status_code == 409
    result = check(client.post(path + "/submit",json=answers))
    assert result["late"] and result["score"] == 1 and result["unanswered"] == 1
