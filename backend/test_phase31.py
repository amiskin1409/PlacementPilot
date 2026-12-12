"""Synthetic profiles used for the Phase 3.1 calibration measurements."""
import json

import pytest

from backend import catalog, match
from backend.routes.insights import verified_answers


PROFILES = {
    "web": {"projects": [
        "Campus Directory", "Built a Python directory for student groups.",
        "Room Planner", "Designed RESTful APIs to reserve rooms.",
    ]},
    "ml": {"projects": [
        "Forecast Study", "Trained a machine learning model using Python.",
        "Evaluated model performance using precision and recall.",
        "Forecast Service", "Implemented model serving with FastAPI for daily forecasts.",
    ]},
    "java": {"projects": [
        "Loans", "Built a Java service using Spring Boot.",
        "Designed RESTful APIs to return loan details.", "Implemented SQL queries for overdue accounts.",
    ]},
    "unrelated": {
        "header": ["student@example.invalid 9999999999 https://github.com/example/sample"],
        "education": ["Bachelor of Arts, Jan 2024"], "skills": ["Calligraphy"],
        "experience": ["Created community exhibits for student groups. Built displays, tested lighting and maintained exhibits."],
        "projects": ["Gallery", "Designed posters for local exhibitions."],
        "summary": [" ".join(["Student volunteers supported the exhibition throughout the annual event."] * 22)],
    },
}


def test_format_and_unrelated_projects_have_zero_technical_weight():
    for role in catalog.roles():
        result = match.role_fit({"sections": PROFILES["unrelated"]}, role)
        assert result["ats"]["format_score"] == 88
        assert result["project_score"] == result["readiness"] == 0, role


def test_header_only_keyword_does_not_establish_readiness():
    result = match.insights({"sections": {"header": ["Python"]}, "target": {"required": ["Python"]}})
    assert result["required_score"] == 100
    assert result["readiness"] == 0


def test_web_projects_and_ai_implementation():
    web = match.role_fit({"sections": PROFILES["web"]}, "applied-ai-engineer")
    ml = match.role_fit({"sections": PROFILES["ml"]}, "applied-ai-engineer")
    assert len(web["project_evidence"]) == 2
    assert web["project_score"] == 0 < ml["project_score"] < 100
    assert ml["readiness"] > web["readiness"]
    assert match.role_fit({"sections": PROFILES["java"]}, "java-backend")["project_score"] > 0


def test_project_coverage_depth_and_duplicate_invariance():
    claim = "Built a Python tool for library inventory."
    second = "Implemented SQL queries to retrieve library records."
    def result(projects, required):
        return match.insights({"sections": {"projects": projects}, "target": {"required": required}})["project_score"]
    assert result(["Library", claim], ["Python"]) == 25
    assert result(["Library", claim], ["Python", "SQL"]) == 12.5
    assert result(["Library", claim, claim, "Clone", claim], ["Python", "SQL"]) == 12.5
    assert result(["Library", claim, "Clone", claim.replace("Python", "Python Python")], ["Python", "SQL"]) == 12.5
    assert result(["Library", claim, second], ["Python", "SQL"]) == 50
    assert result(["Library", claim, second, "Accounts", "Built Python software to reconcile accounts.",
                   "Implemented SQL reports for customer billing."], ["Python", "SQL"]) == 100
    assert result(["Library", "Built Python Python Python."], ["Python"]) == 0
    assert result(["Library", "Built a Python tool for 200 users."], ["Python"]) == 50


@pytest.mark.parametrize("section,claim,state", [
    ("projects", "Developed a pipeline using supervised learning algorithms.", "missing"),
    ("projects", "Implemented algorithms for supervised learning.", "missing"),
    ("projects", "Designed a custom sorting algorithm for an inventory index.", "demonstrated"),
    ("projects", "Implemented binary search.", "demonstrated"),
    ("coursework", "Data Structures and Algorithms", "academic"),
    ("coursework", "DSA", "academic"),
    ("skills", "Algorithms", "listed"),
])
def test_algorithm_context(section, claim, state):
    result = match.insights({"sections": {section: [claim]}, "target": {"required": ["Algorithms"]}})
    assert result["rows"][0]["evidence_state"] == state
    if state == "missing":
        assert result["readiness"] == result["required_score"] == result["project_score"] == 0


def test_mandatory_partition_and_sql_verification():
    target = ["Java", "React", "Operating Systems", "Git", "SQL", "Figma"]
    sections = {"projects": ["Index", "Built a Java index for university records.", "Stack: React, PostgreSQL"],
                "coursework": ["Operating Systems"], "skills": ["Git"]}
    result = match.insights({"sections": sections, "target": {"required": target}})
    assert result["mandatory_status"] == {
        "demonstrated": ["Java"], "associated": ["React"], "academic_or_listed": ["Operating Systems", "Git"],
        "verify": ["SQL"], "missing": ["Figma"]}
    assert next(r for r in result["rows"] if r["skill"] == "SQL")["exact"] == 0
    sections["projects"].append("Implemented SQL queries for inventory records.")
    assert "SQL" in match.insights({"sections": sections, "target": {"required": target}})["mandatory_status"]["demonstrated"]


def test_packs_and_saved_targets_use_the_same_focus():
    profile = {"sections": PROFILES["ml"]}
    ranking = match.role_fit_breakdown(profile)
    assert ranking["roles"][:5] == ranking["recommendations"]
    assert ranking["best"] == ranking["roles"][0]
    signatures = set()
    for role in ranking["roles"]:
        pack = catalog.role(role["id"])
        signature = frozenset(pack["required"])
        assert signature not in signatures
        signatures.add(signature)
        options = {opt for slot in signature for opt in slot.split(" or ")}
        assert set(pack["projectFocus"]) <= options | signature
        result = match.insights({**profile, "target": pack})
        assert result["readiness"] == role["readiness"]
        all_slots = sum(role["mandatory_status"].values(), [])
        assert len(all_slots) == len(set(all_slots)) == len(signature)
        assert set(all_slots) == signature


def test_payment_workflow_requires_database_specific_evidence():
    def row(claim):
        return match.insights({"sections": {"projects": [claim]}, "target": {"required": ["Transactions"]}})["rows"][0]
    assert row("Implemented transaction management for incoming payments.")["exact"] == 0
    assert row("Implemented database transactions with rollback for payments.")["exact"] == 1


def test_coding_answers_keep_their_own_topics():
    row = {"id": "synthetic-question", "section": "coding", "topic": "Search", "is_correct": True}
    answers = [json.dumps({"review": [row]}), json.dumps({"review": [row]})]
    assert verified_answers(answers, section="coding") == {"Search": 1}
    assert verified_answers(answers) == {}
