"""Synthetic profiles for the reviewed résumé recommendation contract."""
import pytest

from backend import catalog, evidence, match


@pytest.mark.parametrize("section,lines,expected,missing", [
    ("projects", ["Service", "Stack: Java, React", "Designed RESTful APIs using Spring Boot.",
                  "Engineered a PostgreSQL database schema."],
     {"Java": "associated", "React": "associated", "PostgreSQL": "demonstrated",
      "Database Design": "demonstrated", "REST APIs": "demonstrated", "API Design": "demonstrated",
      "Spring Boot": "demonstrated"}, ["SQL", "JavaScript", "TypeScript"]),
    ("projects", ["Built a Python backend using FastAPI."], {"Python": "demonstrated", "FastAPI": "demonstrated"}, ["Generative AI"]),
    ("projects", ["Site", "Stack: React, Django, PostgreSQL", "Admin", "Stack: React"],
     {"React": "associated", "Django": "associated"}, ["SQL", "TypeScript"]),
    ("projects", ["Performed feature engineering, data preprocessing, and model training.",
                  "Developed a machine learning pipeline using supervised learning algorithms."],
     {s: "demonstrated" for s in ["Machine Learning", "Supervised Learning", "Feature Engineering",
                                  "Data Preprocessing", "Model Training"]}, ["Deep Learning"]),
    ("projects", ["Built a dashboard to visualize market trends.", "Stack: React"],
     {"Data Visualization": "demonstrated", "React": "associated"}, ["JavaScript"]),
    ("coursework", ["Operating Systems, OOP"], {"Operating Systems": "academic", "OOP": "academic"}, ["Java"]),
    ("skills", ["Git, Figma, Git, Figma"], {"Git": "listed", "Figma": "listed"}, ["TypeScript"]),
    ("experience", ["Processed financial transactions for retail accounts."], {}, ["Transactions", "SQL"]),
    ("projects", ["Optimized backend processing and database queries.", "Stack: PostgreSQL"],
     {"Query Optimization": "demonstrated", "PostgreSQL": "associated"}, ["SQL"]),
    ("projects", ["Evaluated model performance using precision, recall and ROC-AUC."],
     {"Model Evaluation": "demonstrated"}, ["Deep Learning"]),
    ("experience", ["Built APIs in Python without Docker.", "Currently learning Kubernetes.",
                    "No AWS experience but implemented authentication for users."],
     {"Python": "demonstrated", "Authentication": "demonstrated"}, ["Docker", "Kubernetes", "AWS", "Authorization"]),
    ("certifications", ["Google Cloud certification"], {}, ["AWS"]),
    ("skills", [], {}, ["Python", "React"]),
])
def test_profile_evidence(section, lines, expected, missing):
    snapshot = {"sections": {section: lines}, "target": {"required": [*expected, *missing]}}
    result = match.insights(snapshot)
    rows = {r["skill"]: r for r in result["rows"]}
    for skill, state in expected.items():
        row = rows[skill]
        assert row["evidence_state"] == state and row["present"]
        assert row["source"] == section and row["excerpt"] in lines
    for skill in missing:
        assert rows[skill]["evidence_state"] == "missing" and not rows[skill]["present"]
    if not lines:
        assert result["readiness"] == 0
    if "Query Optimization" in expected:
        assert any("Verify SQL" in action for action in result["next_actions"])


def test_all_packs_and_recommendation_views():
    profile = {"sections": {"projects": ["Service", "Built a web API using Django."]}}
    ranking = match.role_fit_breakdown(profile)
    assert len(ranking["roles"]) == len(catalog.roles()) == 37
    assert ranking["roles"][:5] == ranking["recommendations"]
    assert ranking["best"] == ranking["roles"][0]
    assert [r["readiness"] for r in ranking["roles"]] == sorted(
        (r["readiness"] for r in ranking["roles"]), reverse=True)
    for role in ranking["roles"]:
        pack = catalog.role(role["id"])
        assert pack["required"] and pack["preferred"] and pack["projectIdeas"]
        options = [catalog.canonical(opt) for group in pack["required"] + pack["preferred"]
                   for opt in group.split(" or ")]
        assert len(options) == len(set(options)), role["id"]
        assert all(opt in catalog.SKILLS for opt in options), role["id"]
        result = match.role_fit(profile, role["id"])
        assert role["readiness"] == result["readiness"]
        assert 0 <= role["readiness"] <= 100
        assert sum(c["original_weight"] for c in role["breakdown"]) == 95
        assert role["band"] == match._fit_band(role["readiness"])
    backend = match.role_fit(profile, "backend-developer")
    stack = next(row for row in backend["rows"] if " or " in row["skill"])
    recommended = next(r for r in ranking["roles"] if r["id"] == "backend-developer")
    assert recommended["projects"][0]["title"] == "Service"
    assert stack["skill"] in recommended["projects"][0]["demonstrated"]
    assert stack["matched_option"] == "Django" and stack["exact"] == 1


def test_cache_revision_owner_and_versions(monkeypatch):
    profile = {"sections": {"skills": ["Git"]}}
    first = match.saved_ranking("synthetic-a", profile)
    assert match.saved_ranking("synthetic-a", profile) is first
    assert match.saved_ranking("synthetic-b", profile) is not first
    for version in ["SCORING_VERSION", "TAXONOMY_VERSION", "ROLE_VERSION"]:
        monkeypatch.setattr(match, version, f"changed-{version}")
        revised = match.saved_ranking("synthetic-a", profile)
        assert revised is not first
        first = revised
    profile["sections"]["skills"].append("Docker")
    added = match.saved_ranking("synthetic-a", profile)
    assert added != first
    profile["sections"]["skills"].remove("Docker")
    assert match.saved_ranking("synthetic-a", profile) == first


def test_negation_after_a_token():
    assert not catalog.mentions("Docker", "Git, Docker (currently learning), Figma")
    assert catalog.mentions("Figma", "Git, Docker (currently learning), Figma")


def test_transaction_context_and_keyword_separation():
    assert catalog.mentions("Transactions", "Handled database transactions using rollback.")
    assert not catalog.mentions("Transactions", "Processed financial transactions. Commit changes to Git.")
    result = match.insights({"sections": {"projects": ["Engineered a relational schema for inventory."]},
                             "target": {"required": ["Database Design"]}})
    assert result["required_evidence"] == 100
    assert result["required_score"] == result["ats"]["keyword_score"] == 0
