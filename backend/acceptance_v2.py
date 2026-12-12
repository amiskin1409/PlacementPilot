"""Acceptance checks for the Phase 2 preparation features.

Run with: .\\.venv\\Scripts\\python.exe -m backend.acceptance_v2
Uses a disposable SQLite database by default.
"""
import os
import tempfile
from datetime import date, timedelta
from pathlib import Path

temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = os.getenv("PLACEMENT_TEST_DATABASE_URL") or "sqlite:///" + (
    Path(temp.name) / "v2.db"
).as_posix()

from fastapi.testclient import TestClient  # noqa: E402

from .db import engine  # noqa: E402
from .demo import PASSWORD, seed  # noqa: E402
from .evidence import DEMO_JD  # noqa: E402
from .main import app  # noqa: E402


def check(response):
    assert response.is_success, (response.status_code, response.text)
    return response.json()


def run():
    seed()
    client = TestClient(app)
    check(client.post("/api/auth/login", json={"email": "asha@demo.local", "password": PASSWORD}))

    roles = check(client.get("/api/roles"))
    assert len(roles) >= 6 and any(role["id"] == "software-engineer" for role in roles)
    assert check(client.get("/api/roles/software-engineer"))["name"] == "Software Engineer"
    assert len(check(client.get("/api/skills"))) > 50
    assert check(client.get("/api/resources/Java"))["resources"]

    insight = check(client.get("/api/profile/insights?role=software-engineer"))
    assert 0 <= insight["role_fit"] <= 100
    assert insight["ats"]["checks"] and 0 <= insight["ats"]["score"] <= 100
    assert insight["rows"] and insight["next_actions"]
    assert check(client.get("/api/profile/recommend-role"))["recommendation"]["id"]

    target = check(client.post("/api/parse/target", json={"raw": DEMO_JD}))
    analysis = check(
        client.post(
            "/api/analyses",
            json=dict(raw=DEMO_JD, title="Roadmap target", kind="Placement notice", target=target),
        )
    )
    detail = check(client.get(f"/api/analyses/{analysis['id']}/insights"))
    assert detail["rows"] and detail["ats"]["score"] >= 0
    # The saved target must win over the global role selector, otherwise the
    # analysis page would show different requirements from the saved analysis.
    scoped = check(client.get(f"/api/analyses/{analysis['id']}/insights?role=software-engineer"))
    assert scoped["required"] == analysis["target"]["required"]
    assert scoped["preferred"] == analysis["target"]["preferred"]

    deadline = (date.today() + timedelta(days=60)).isoformat()
    plan = check(
        client.post(
            f"/api/analyses/{analysis['id']}/roadmap",
            json={"role": "software-engineer", "hours_per_week": 6, "target_date": deadline},
        )
    )
    assert plan["steps"] and plan["weeks"] >= 1
    step = plan["steps"][0]
    assert step["resources"] and step["project"]["title"]
    updated = check(
        client.patch(
            f"/api/roadmaps/{plan['id']}",
            json={"step_id": step["id"], "status": "done"},
        )
    )
    assert updated["progress"]["done"] == 1
    assert check(client.get(f"/api/analyses/{analysis['id']}/roadmap"))["id"] == plan["id"]

    meta = check(client.get("/api/practice/meta?role=software-engineer"))
    assert meta["counts"]["aptitude"] >= 5
    attempt = check(
        client.post(
            "/api/practice/attempts",
            json={
                "role": "software-engineer",
                "sections": ["aptitude", "core"],
                "per_section": 3,
                "duration_min": 10,
            },
        )
    )
    assert attempt["total"] == 6
    assert all("answer" not in question for question in attempt["questions"])
    assert check(client.get(f"/api/practice/attempts/{attempt['id']}"))["remaining"] >= 0
    answers = {question["id"]: 0 for question in attempt["questions"]}
    result = check(client.post(f"/api/practice/attempts/{attempt['id']}/submit", json={"answers": answers}))
    assert result["status"] == "submitted" and result["total"] == 6
    assert len(result["review"]) == 6 and result["per_topic"]
    assert check(client.get(f"/api/practice/attempts/{attempt['id']}"))["percent"] == result["percent"]
    assert check(client.get("/api/practice/attempts"))

    jobs = check(client.get("/api/jobs?sort=fit"))
    assert jobs["total"] >= 5
    top = jobs["jobs"][0]
    assert 0 <= top["match"]["fit"] <= 100
    assert check(client.post(f"/api/jobs/{top['id']}/save"))["saved"] is True
    assert any(job["saved"] for job in check(client.get("/api/jobs?saved_only=true"))["jobs"])
    check(client.post(f"/api/jobs/{top['id']}/save"))

    tracked = check(client.post("/api/tracker", json={"job_id": top["id"], "status": "applied"}))
    assert tracked["status"] == "applied" and tracked["apply_url"].startswith("http")
    moved = check(client.patch(f"/api/tracker/{tracked['id']}", json={"status": "interview"}))
    assert moved["status"] == "interview"
    tracker = check(client.get("/api/tracker"))
    assert tracker["counts"]["interview"] == 1
    check(client.delete(f"/api/tracker/{tracked['id']}"))
    assert check(client.get("/api/tracker"))["items"] == []

    interview = check(client.get("/api/interview?role=software-engineer"))
    assert interview["platform"].startswith("https://www.incruit.online")
    assert interview["checklist"] and interview["prep_questions"]
    session = check(client.post("/api/interview/sessions", json={"role": "software-engineer", "scheduled": "2026-12-20"}))
    completed = check(
        client.patch(
            f"/api/interview/sessions/{session['id']}",
            json={"status": "completed", "rating": 4, "notes": "Clear project explanation."},
        )
    )
    assert completed["status"] == "completed" and completed["rating"] == 4

    dashboard = check(client.get("/api/dashboard"))
    assert dashboard["readiness"]["parts"] and 0 <= dashboard["readiness"]["score"] <= 100
    assert dashboard["practice"]["attempts"] >= 1
    assert dashboard["roadmap"]["progress"]["done"] == 1
    assert dashboard["next_actions"]

    question = next(q for q in interview["prep_questions"] if "last seat" in q)
    result = check(client.post("/api/interview/feedback", json={"question": question, "answer": "I would check the seat first."}))
    assert result["rubric"]["review"] and result["rubric"]["followup"]
    updated = check(client.post(f"/api/analyses/{analysis['id']}/roadmap", json={"role": "software-engineer"}))
    assert any("interview practice: SQL" in advice for advice in updated["advice"])
    result = check(client.post("/api/interview/feedback", json={"question": question,
                   "answer": "Use a transaction with a lock. Rollback on a conflict and retry."}))
    assert not result["rubric"]["review"]
    if updated["steps"]:
        project = updated["steps"][0]["project"]
        assert project["target_skills"] and project["milestones"] and project["checkpoint"]

    status = check(client.get("/api/ai/status"))
    assert status["provider"] in ("rules", "llm")
    polished = check(client.post("/api/ai/polish", json={"lines": ["I was responsible for building a Java API."]}))
    assert polished["suggestions"][0]["after"]

    check(client.post("/api/logout"))
    assert client.get("/api/dashboard").status_code == 401
    check(client.post("/api/auth/login", json={"email": "asha@demo.local", "password": PASSWORD}))
    # Deletion requires a current password and only touches the signed-in workspace.
    sibling = TestClient(app)
    check(sibling.post("/api/auth/login", json={"email": "dev@demo.local", "password": PASSWORD}))
    assert client.request("DELETE", "/api/account", json={"password": "wrong"}).status_code == 403
    assert client.get("/api/workspace").is_success
    check(client.request("DELETE", "/api/account", json={"password": PASSWORD}))
    assert client.get("/api/workspace").status_code == 401
    assert sibling.get("/api/workspace").is_success
    assert client.post("/api/ai/polish", json={"lines": ["Built a service."]}).status_code == 401
    limited = None
    for _ in range(21):
        limited = client.post("/api/auth/login", json={"email": "invalid@demo.local", "password": PASSWORD})
        if limited.status_code == 429:
            break
    assert limited.status_code == 429 and limited.headers["retry-after"] == "60"
    print("PASS: roles, insights, ATS, roadmap, timed tests, jobs, tracker, interview, dashboard, AI fallback and logout.")


if __name__ == "__main__":
    try:
        run()
    finally:
        engine.dispose()
        temp.cleanup()
