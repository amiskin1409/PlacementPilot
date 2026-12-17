"""Synthetic regressions for reviewed projects, approvals and dashboard signals."""
from io import BytesIO
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from pypdf import PdfReader

from backend import evidence
from backend.routes.dashboard import completeness
from backend.test_phase4 import client


PAIR = """PROJECTS

Placement Tracker - Built a REST API with Python,
FastAPI and PostgreSQL handling 500+ requests/min.

Query Cache - Implemented Redis-backed caching
and reduced median latency by 35%."""

NUMBERED = """PROJECTS
1. Portfolio Management Platform
   Java, Spring Boot, PostgreSQL, React

2. Stock Market Analytics Dashboard
   Python, FastAPI, React, PostgreSQL

3. Financial Transaction Fraud Detection System
   Python, Scikit-learn, Flask"""


def checks(raw):
    profile = {"raw": raw, "sections": evidence.resume_sections(raw)}
    return {row["label"]: row["pass"] for row in completeness(profile)["checks"]}


def test_lock_satisfies_direct_runtime_requirements():
    root = Path(__file__).resolve().parents[1]
    locked = dict(line.split("==") for line in (root / "requirements.lock.txt").read_text().splitlines() if line)
    versions = {name.casefold(): version for name, version in locked.items()}
    for line in (root / "requirements.txt").read_text().splitlines():
        requirement = Requirement(line)
        assert requirement.specifier.contains(versions[requirement.name.casefold()]), line


@pytest.mark.parametrize("separator", [" - ", " – ", ": "])
def test_inline_projects_and_wrapped_claims(separator):
    sections = evidence.resume_sections(PAIR.replace(" - ", separator))
    blocks = [evidence.describe_project(block) for block in evidence.project_blocks(sections["projects"])]
    assert [b["title"] for b in blocks] == ["Placement Tracker", "Query Cache"]
    assert blocks[0]["technologies"] == ["REST APIs", "Python", "FastAPI", "PostgreSQL"]
    assert blocks[1]["technologies"] == ["Redis"]
    assert blocks[0]["metrics"][0]["text"] == "500+ requests/min"
    assert "35%" in blocks[1]["metrics"][0]["text"]
    assert checks(PAIR)["Two concrete projects"]
    for skill, block in (("FastAPI", blocks[0]), ("Redis", blocks[1])):
        row = evidence.evaluate(skill, {"sections": sections, "decisions": {}})
        assert (row["project"], row["level"]) == (block["title"], 4)
        assert row["excerpt"] in block["activities"]


def test_numbered_projects_keep_shared_stacks_associated():
    blocks = evidence.project_blocks(evidence.resume_sections(NUMBERED)["projects"])
    assert [(b["title"], evidence.describe_project(b)["technologies"]) for b in blocks] == [
        ("Portfolio Management Platform", ["Java", "Spring Boot", "PostgreSQL", "React"]),
        ("Stock Market Analytics Dashboard", ["Python", "FastAPI", "React", "PostgreSQL"]),
        ("Financial Transaction Fraud Detection System", ["Python", "scikit-learn", "Flask"]),
    ]
    assert not checks(NUMBERED)["Two concrete projects"]


def test_duplicate_activities_and_bullets_are_not_new_projects():
    raw = """PROJECTS
Cache Service
Technologies: Redis, Python
- Built a Redis-backed cache for reports.
2. Tested cold reads - retries were bounded.
It supports local clients: requests are queued.
Query Service: Built a Redis-backed cache for reports.
Stack: Redis, Python"""
    blocks = evidence.project_blocks(evidence.resume_sections(raw)["projects"])
    assert [b["title"] for b in blocks] == ["Cache Service", "Query Service"]
    assert len(blocks[0]["lines"]) == 5
    assert checks(raw)["Two concrete projects"] is False


@pytest.mark.parametrize("link,valid", [
    ("candidate.github.io", True), ("Portfolio: student.example/work", True),
    ("GitHub: github.com/student", True), ("bitbucket.org/student/query-cache", True),
    ("https://docs.example/tools", False), ("https://github.com/features/actions", False),
    ("https://github.com.evil.example/student", False), ("GitHub: https://unrelated.example", False),
])
def test_reviewed_profile_links(link, valid):
    assert checks(link)["Portfolio or code link"] is valid
    assert evidence.has_portfolio_url(link) is valid


def test_repository_detail_requires_repository_path():
    lines = ["Index", "Built a Python index for records.", "GitHub: github.com/student"]
    def describe():
        return evidence.describe_project(evidence.project_blocks(lines)[0])
    assert describe()["repositories"] == []
    lines[-1] = "Code: bitbucket.org/student/index"
    assert describe()["repositories"] == ["bitbucket.org/student/index"]
    assert evidence.evaluate("Python", {"sections": {"projects": lines}, "decisions": {}})["level"] == 4


def test_descriptive_adjectives_are_neither_titles_nor_technologies():
    raw = "PROJECTS\nQuery Cache\nFast, reliable\nBuilt a Redis cache for reports.\nStack: NimbusWidget"
    blocks = evidence.project_blocks(evidence.resume_sections(raw)["projects"])
    assert [block["title"] for block in blocks] == ["Query Cache"]
    assert evidence.describe_project(blocks[0])["technologies"] == ["Redis", "NimbusWidget"]
    assert evidence.technologies("Python, reliable") == ["Python"]


def test_inline_projects_order_approval_and_export(client):
    repeated = "I built a script in order to validate local data"
    raw = PAIR.replace("\n\nQuery Cache", "\n" + repeated + "\n\nQuery Cache") + "\n" + repeated
    uploaded = client.post("/api/upload", files={"file": ("projects.txt", raw, "text/plain")})
    assert uploaded.is_success and client.put("/api/profile", json=uploaded.json()).is_success
    master = client.get("/api/workspace").json()["profile"]
    jd = "Required: Redis."
    saved = client.post("/api/analyses", json={"title": "Cache developer", "kind": "Placement notice",
                        "raw": jd, "target": evidence.parse_target(jd)}).json()
    path = "/api/analyses/" + saved["id"]
    assert [b["title"] for b in saved["project_blocks"]] == ["Placement Tracker", "Query Cache"]
    def approve(key, revision):
        response = client.patch(path, json={"action": "approval", "key": key, "revision": revision, "enabled": True})
        assert response.is_success, response.text
        return response.json()
    # Approve only the first source occurrence. Ranking moves it to second position.
    source_index = master["sections"]["projects"].index(repeated)
    ordered = approve("order:projects", saved["revision"])
    approved = approve(f"bullet:{source_index}", ordered["revision"])
    first, second = approved["project_blocks"]
    edited = "Built a script to validate local data."
    assert first["title"] == "Query Cache" and repeated in first["lines"]
    assert second["title"] == "Placement Tracker" and edited in second["lines"]
    export = client.post(path + "/approved-exports", json={"revision": approved["revision"], "project_order": [1, 0]})
    assert export.is_success, export.text
    pdf = client.get("/api/approved-exports/" + export.json()["id"] + "/pdf")
    text = " ".join(" ".join(p.extract_text() for p in PdfReader(BytesIO(pdf.content)).pages).split())
    before, after = text.split("Query Cache", 1)
    assert "Placement Tracker" in before and edited in before and "500+ requests/min." in before
    assert repeated in after and "35%" in after and edited not in after
    assert client.get("/api/workspace").json()["profile"] == master


def test_zero_score_attempt_is_submitted_without_changing_resume_evidence(client):
    profile = client.get("/api/workspace").json()["profile"]
    jd = "Required: Java, SQL."
    analysis = client.post("/api/analyses", json={"title": "Synthetic role", "kind": "Placement notice",
                           "raw": jd, "target": evidence.parse_target(jd)}).json()
    path = "/api/analyses/" + analysis["id"] + "/insights"
    before = client.get(path).json()
    attempt = client.post("/api/practice/attempts", json={"role": "software-engineer", "sections": ["core"],
                          "per_section": 1, "duration_min": 10}).json()
    assert client.post("/api/practice/attempts/" + attempt["id"] + "/submit", json={"answers": {}}).is_success
    dashboard = client.get("/api/dashboard").json()
    assert dashboard["practice"]["best"] == 0 and dashboard["practice"]["attempts"] == 1
    assert "Take your first timed mock test." not in dashboard["next_actions"]
    row = dashboard["analyses"][0]
    assert row["keyword_score"] == before["ats"]["keyword_score"] and row["technical_readiness"] == before["readiness"]
    assert client.get(path).json()["rows"] == before["rows"]
    assert client.get("/api/workspace").json()["profile"] == profile
