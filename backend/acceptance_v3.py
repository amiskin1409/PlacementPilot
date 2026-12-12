"""Acceptance checks for the "Prepare" upgrade.

Run with: .\\.venv\\Scripts\\python.exe -m backend.acceptance_v3

Covers role-fit ranking, explainable ATS groups, the review + rewritten résumé
(including its selectable-text PDF), unique questions per attempt, the coding
section and the live-jobs switch being off without keys.
"""
import os
import tempfile
from pathlib import Path

# Keep the run deterministic: no LLM and no live job provider, even if the
# developer's shell already exports keys.
for name in (
    "OPENAI_API_KEY",
    "LLM_API_KEY",
    "LLM_BASE_URL",
    "OPENAI_BASE_URL",
    "JOBS_PROVIDER",
    "JOBS_API_KEY",
    "JOBS_APP_KEY",
    "JOBS_APP_ID",
):
    os.environ.pop(name, None)

temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = os.getenv("PLACEMENT_TEST_DATABASE_URL") or "sqlite:///" + (
    Path(temp.name) / "v3.db"
).as_posix()

from fastapi.testclient import TestClient  # noqa: E402

from .db import engine  # noqa: E402
from .demo import PASSWORD, seed  # noqa: E402
from .evidence import DEMO_JD  # noqa: E402
from .main import app  # noqa: E402


def check(response):
    assert response.is_success, (response.status_code, response.text)
    return response.json()


def unique(values):
    return len(set(values)) == len(values)


def run():
    seed()
    client = TestClient(app)
    check(client.post("/api/auth/login", json={"email": "asha@demo.local", "password": PASSWORD}))

    # 1. Role-fit ranking across every pack.
    fit = check(client.get("/api/profile/role-fit"))
    ids = [item["id"] for item in fit["roles"]]
    assert len(ids) >= 10 and unique(ids)
    for role_id in ("ml-engineer", "devops-engineer", "qa-engineer", "business-analyst"):
        assert role_id in ids
    scores = [item["readiness"] for item in fit["roles"]]
    assert scores == sorted(scores, reverse=True), "role fit must be ordered"
    assert fit["best"] and fit["best"]["id"] == ids[0]
    assert 0 <= fit["best"]["fit"] <= 100
    for item in fit["roles"]:
        assert item["band"] and 0 <= item["format_score"] <= 100
        assert item["keyword_score"] is None or 0 <= item["keyword_score"] <= 100
        assert isinstance(item["strengths"], list) and isinstance(item["gaps"], list)

    # Identical reviewed input has identical scores in role ranking and saved analysis.
    from .catalog import role as role_pack
    from .match import insights
    from .evidence import resume_sections
    raw = "Projects\nBuilt a Python dashboard to monitor daily inventory."
    snapshot = {"original": raw, "sections": resume_sections(raw), "target": {"required": ["Python", "SQL"]}}
    result = insights(snapshot)
    assert result["role_fit"] == result["ats"]["keyword_score"] == 50
    assert result["ats"]["score"] == round((50 + result["ats"]["format_score"]) / 2)
    snapshot["target"] = {"preferred": ["Python"]}
    assert insights(snapshot)["role_fit"] == 100
    snapshot["target"] = {"required": ["Python"], "preferred": ["SQL"]}
    assert insights(snapshot)["role_fit"] == insights(snapshot)["ats"]["keyword_score"] == 75
    snapshot["target"] = {"required": ["Pandas"]}
    assert insights(snapshot)["role_fit"] == 0 and insights(snapshot)["ats"]["keyword_score"] == 0
    snapshot["sections"]["skills"] = ["Pandas"]
    assert insights(snapshot)["role_fit"] == 100 and insights(snapshot)["ats"]["keyword_score"] == 100
    pack = role_pack(fit["best"]["id"])
    saved = check(client.post("/api/analyses", json={"kind": "Role template", "title": pack["name"], "raw": pack["summary"],
                  "target": {"required": pack["required"], "preferred": pack["preferred"], "responsibilities": [], "eligibility": [], "deadlines": []}}))
    same = check(client.get("/api/analyses/" + saved["id"] + "/insights"))
    assert same["readiness"] == fit["best"]["readiness"]
    assert same["role_fit"] == fit["best"]["fit"] and same["ats"]["score"] == fit["best"]["ats_score"]

    # Save and re-read edited skills with the original upload still intact.
    original = check(client.get("/api/workspace"))["profile"]
    synthetic = {**original, "sections": {**original["sections"], "skills": ["Python, Figma"]}}
    def save_skills(lines):
        synthetic["sections"]["skills"] = lines
        check(client.put("/api/profile", json=synthetic))
        current = check(client.get("/api/workspace"))["profile"]
        assert current["raw"] == original["raw"]
        return current
    edited = save_skills(["Python, Figma", "python3", "Docker"])
    assert edited["sections"]["skills"] == ["Python, Figma", "Docker"]
    before = check(client.get("/api/profile/role-fit"))
    check(client.post("/api/logout"))
    check(client.post("/api/auth/login", json={"email": "asha@demo.local", "password": PASSWORD}))
    assert check(client.get("/api/workspace"))["profile"] == edited
    assert save_skills(["Python"])["sections"]["skills"] == ["Python"]
    after = check(client.get("/api/profile/role-fit"))
    def readiness(result, role_id):
        return next(r["readiness"] for r in result["roles"] if r["id"] == role_id)
    assert readiness(after, "ui-ux-designer") < readiness(before, "ui-ux-designer")
    check(client.put("/api/profile", json=original))
    restored = check(client.get("/api/profile/role-fit"))
    assert restored["roles"] == fit["roles"]

    # 2. ATS is explainable and split into format + keyword groups.
    insight = check(client.get("/api/profile/insights?role=data-scientist"))
    ats = insight["ats"]
    assert 0 <= ats["score"] <= 100
    assert 0 <= ats["format_score"] <= 100
    assert ats["keyword_score"] is not None
    assert ats["format"]["checks"] and ats["keyword"]["checks"]
    assert len(ats["format"]["checks"]) + len(ats["keyword"]["checks"]) == len(ats["checks"])
    for group in ("format", "keyword"):
        for item in ats[group]["checks"]:
            assert item["group"] == group
            assert item["label"] and item["detail"]
            if not item["pass"]:
                assert item["fix"], f"{item['key']} is failing without a fix hint"
    # 2b. Parsing survives real-world heading styles, and keyword coverage
    # reads the whole text even when section detection fails.
    from .evidence import resume_sections
    parsed = resume_sections(
        "RAHUL SHARMA\nrahul@example.com\nTECHNICAL SKILLS: Java, SQL\n"
        "WORK EXPERIENCE\nBuilt REST APIs in Java for 2,000 users.\n"
        "ACADEMIC PROJECTS\nDeveloped a library tracker with Spring Boot."
    )
    assert parsed["skills"] and parsed["experience"] and parsed["projects"], parsed
    scrambled = "Rahul\nJava SQL Python\nBuilt REST APIs in Java for 2,000 users."
    scrambled_insight = insights(
        {"original": scrambled, "sections": resume_sections(scrambled),
         "target": {"required": ["Java", "SQL"], "preferred": []}}
    )
    assert scrambled_insight["role_fit"] == 100, scrambled_insight["rows"]

    # Joined and lightly misspelled technology names still count, but NoSQL is
    # not SQL.
    typo = "Rahul\nDatabase: SQLlite, postgresSQL\nBuilt a dashboard for 500 users."
    typo_insight = insights(
        {"original": typo, "sections": resume_sections(typo),
         "target": {"required": ["SQL", "PostgreSQL"], "preferred": []}}
    )
    assert typo_insight["role_fit"] == 50, typo_insight["rows"]
    nosql_insight = insights(
        {"original": "Used NoSQL stores", "sections": resume_sections("Used NoSQL stores"),
         "target": {"required": ["SQL"], "preferred": []}}
    )
    assert nosql_insight["role_fit"] == 0, nosql_insight["rows"]

    # 3. Review, rewritten résumé and its selectable-text PDF.
    target = check(client.post("/api/parse/target", json={"raw": DEMO_JD}))
    analysis = check(
        client.post(
            "/api/analyses",
            json=dict(raw=DEMO_JD, title="Review target", kind="Placement notice", target=target),
        )
    )
    detail = check(client.get(f"/api/analyses/{analysis['id']}/insights"))
    assert detail["ats"]["keyword_score"] is not None

    review = check(client.get(f"/api/analyses/{analysis['id']}/review"))
    assert review["provider"] == "rules", "offline rules must answer without a key"
    assert review["revision"] == analysis["revision"] == 0
    assert review["role"] == analysis["title"]
    assert isinstance(review["plus"], list) and isinstance(review["minus"], list)
    assert review["changes"], "a target this different should produce edits"
    for change in review["changes"]:
        assert change["where"] and change["suggested"] and change["reason"]
    written = review["rewritten"]
    assert written["title"] and (written["summary"] or written.get("header"))
    for key in ("skills", "projects", "experience", "education", "achievements", "to_learn"):
        assert isinstance(written[key], list)
    assert written["summary"] == analysis["sections"]["summary"]
    assert all("[add a measurable result]" not in line for line in written["projects"])
    assert review["notes"]

    pdf = client.get(f"/api/analyses/{analysis['id']}/resume.pdf")
    assert pdf.is_success, (pdf.status_code, pdf.text)
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF"), "PDF must be a real document"

    refreshed = check(client.post(f"/api/analyses/{analysis['id']}/review"))
    assert refreshed["revision"] == 0
    assert any(change.get("section") for change in review["changes"])

    # Adding a missing detail updates the text, score and cached review.
    detail_target = {
        "required": ["Kubernetes"], "preferred": [],
        "responsibilities": [], "eligibility": [], "deadlines": [],
    }
    detail_analysis = check(client.post("/api/analyses", json={
        "title": "Detail target", "kind": "Placement notice",
        "raw": "Required skills: Kubernetes", "target": detail_target,
    }))
    before_detail = check(client.get(f"/api/analyses/{detail_analysis['id']}/insights"))
    assert before_detail["required_score"] == 0
    added = check(client.patch(f"/api/analyses/{detail_analysis['id']}", json={
        "action": "detail", "revision": 0, "section": "projects",
        "detail": "Built a Kubernetes deployment for a Java service used by 2,000 users.",
    }))
    assert added["revision"] == 1
    assert added["original"] == detail_analysis["original"], "Reviewed edits changed the source résumé"
    after_detail = check(client.get(f"/api/analyses/{detail_analysis['id']}/insights"))
    assert after_detail["required_score"] == 100 and after_detail["role_fit"] == 100
    assert "Kubernetes" in added["sections"]["projects"][-1]
    refreshed_detail = check(client.get(f"/api/analyses/{detail_analysis['id']}/review"))
    assert refreshed_detail["revision"] == 1

    # The external checker numbers can be edited after the analysis exists.
    referenced = check(client.patch(f"/api/analyses/{detail_analysis['id']}", json={
        "action": "reference", "revision": 1, "name": "Example checker",
        "fit": 42, "ats": 55, "notes": "Reported by the vendor.",
    }))
    assert referenced["reference"]["fit"] == 42 and referenced["reference"]["ats"] == 55
    assert referenced["revision"] == 2

    # Editing evidence bumps the revision and invalidates the cached review.
    skill = analysis["target"]["required"][0]
    moved = check(
        client.patch(
            f"/api/analyses/{analysis['id']}",
            json={"action": "decision", "revision": 0, "key": skill, "kind": "unresolved"},
        )
    )
    assert moved["revision"] == 1
    after = check(client.get(f"/api/analyses/{analysis['id']}/review"))
    assert after["revision"] == 1

    # 4. Practice: unseen-first, no repeats inside an attempt, coding included.
    meta = check(client.get("/api/practice/meta?role=qa-engineer"))
    assert meta["sections"] == ["aptitude", "core", "technical", "debugging", "coding"]
    assert meta["counts"]["coding"] >= 5 and meta["unseen"]["coding"] >= 5
    first_unseen = meta["unseen"]["aptitude"]

    first = check(
        client.post(
            "/api/practice/attempts",
            json={
                "role": "software-engineer",
                "sections": ["aptitude"],
                "per_section": 10,
                "duration_min": 10,
            },
        )
    )
    first_ids = [item["id"] for item in first["questions"]]
    assert first["total"] == 10 and unique(first_ids)
    second = check(
        client.post(
            "/api/practice/attempts",
            json={
                "role": "software-engineer",
                "sections": ["aptitude"],
                "per_section": 10,
                "duration_min": 10,
            },
        )
    )
    second_ids = [item["id"] for item in second["questions"]]
    assert second["total"] == 10 and unique(second_ids)
    assert not set(first_ids) & set(second_ids), "unseen questions should be served before repeats"

    after_meta = check(client.get("/api/practice/meta?role=qa-engineer"))
    assert after_meta["unseen"]["aptitude"] <= first_unseen - 10

    mixed = check(
        client.post(
            "/api/practice/attempts",
            json={"role": "qa-engineer", "sections": meta["sections"], "per_section": 5, "duration_min": 20},
        )
    )
    mixed_ids = [item["id"] for item in mixed["questions"]]
    assert mixed["total"] == 25 and unique(mixed_ids)
    coding = [item for item in mixed["questions"] if item["section"] == "coding"]
    assert len(coding) == 5
    for item in coding:
        assert item["question"] and len(item["options"]) >= 2
        assert "answer" not in item

    # The expanded bank has 225 questions overall, and even a large attempt
    # draws without replacement.
    assert sum(meta["counts"].values()) >= 200
    assert all(meta["counts"][section] >= 25 for section in meta["sections"])
    big = check(
        client.post(
            "/api/practice/attempts",
            json={"role": "software-engineer", "sections": meta["sections"], "per_section": 20, "duration_min": 60},
        )
    )
    big_ids = [item["id"] for item in big["questions"]]
    assert big["total"] == 100 and unique(big_ids)
    assert {item["section"] for item in big["questions"]} == set(meta["sections"])

    # 5. Live jobs stay off until keys are configured.
    jobs = check(client.get("/api/jobs?sort=fit"))
    assert jobs["live"]["enabled"] is False
    assert jobs["live_count"] == 0
    assert all(not job.get("live") for job in jobs["jobs"])
    blocked = client.post("/api/jobs/refresh", json={"role_id": "software-engineer", "location": ""})
    assert blocked.status_code == 422

    # An absent requirement group must stay absent throughout analysis and planning.
    notice = "Required skills: Java, Kubernetes"
    fields = check(client.post("/api/parse/target", json={"raw": notice}))
    selected = check(client.post("/api/analyses", json={"title": "Campus role", "kind": "Placement notice", "raw": notice, "target": fields}))
    assert selected["tailored"] == selected["sections"]
    path = "/api/analyses/" + selected["id"]
    scored = check(client.get(path + "/insights?role=software-engineer"))
    assert scored["preferred"] == [] and scored["preferred_score"] is None
    plan = check(client.post(path + "/roadmap", json={"role": "software-engineer"}))
    assert [step["skill"] for step in plan["steps"]] == ["Kubernetes"]

    # Personal opportunities and imported listings must survive a refresh.
    from unittest.mock import patch
    imported = {**jobs["jobs"][0], "id": "live-test-1", "live": True}
    with patch.dict(os.environ, {"JOBS_PROVIDER": "jooble", "JOBS_API_KEY": "offline-test"}):
        with patch("backend.job_sources.fetch", return_value=[imported]):
            check(client.post("/api/jobs/refresh", json={}))
        check(client.post("/api/jobs/live-test-1/save"))
        tracked = check(client.post("/api/tracker", json={"job_id": imported["id"]}))
        assert tracked["apply_url"] == imported["apply_url"] and tracked["skills"] == imported["skills"]
        with patch("backend.job_sources.fetch", return_value=[]):
            check(client.post("/api/jobs/refresh", json={}))
        assert check(client.get("/api/jobs/live-test-1"))["saved"]
        assert any(job["id"] == imported["id"] for job in check(client.get("/api/jobs?saved_only=true"))["jobs"])
    personal = check(client.post("/api/tracker/personal", json={"company": "Campus employer", "role": "Graduate", "status": "applied"}))
    assert check(client.patch("/api/tracker/" + personal["id"], json={"status": "interview"}))["applied"]
    assert client.post("/api/tracker/personal", json={"company": " ", "role": "Graduate"}).status_code == 422

    print(
        "PASS: role-fit ranking, ATS groups, review + rewritten PDF, "
        "unique unseen questions, coding section and live-jobs switch."
    )


if __name__ == "__main__":
    try:
        run()
    finally:
        engine.dispose()
        temp.cleanup()
