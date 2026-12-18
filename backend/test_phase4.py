"""Fictional vacancies and an anonymized undergraduate profile for the JD audit."""
import sys
from statistics import median
from time import perf_counter
from unittest.mock import patch

import pytest
from backend import evidence, match, eligibility
from backend.requirements_parser import normalize_target
from backend.requirements_parser import parse_target

RESUME = """Education
Bachelor of Science in Computer Science (currently pursuing)
CGPA: 8.35/10
Skills
Java, Python, C, C++, React, Spring Boot, FastAPI, Flask, PostgreSQL, SQLite, Git
Coursework
Object-Oriented Programming, Data Structures and Algorithms
Projects
Portfolio Management Platform
Stack: Java, React, Spring Boot, PostgreSQL
Designed RESTful APIs using Spring Boot for portfolio updates.
Engineered a PostgreSQL database schema for portfolio holdings.
Implemented user authentication for portfolio accounts.
Stock Market Analytics Dashboard
Built a FastAPI dashboard to visualize stock market trends.
Optimized backend data processing and database queries.
Financial Transaction Fraud Detection System
Developed a machine learning pipeline using supervised learning algorithms.
Performed feature engineering, data preprocessing, and model training using Python.
Evaluated model performance using Precision, Recall, F1-Score, and ROC-AUC.
Experience
No professional experience."""

JAVA = """Company: Test Technologies Pvt. Ltd.
Role: Associate Java Backend Developer
Experience: Fresher / 0–1 years.
Required:
- Java
- Spring Boot
- REST APIs
- SQL
- PostgreSQL
- Object-Oriented Programming
- Data Structures and Algorithms
- Git
Preferred:
- Docker
- JUnit
- Hibernate
- Maven
- Microservices
- AWS
Responsibilities:
- Develop backend services using Java and Spring Boot.
- Design RESTful APIs.
- Design relational database schemas.
- Optimize database queries.
- Implement user authentication.
- Write unit tests and participate in code reviews.
Qualification:
Bachelor's degree in Computer Science or related discipline."""
ML = """Required: Python, Machine Learning, Data Preprocessing, Feature Engineering, Model Training, Model Evaluation and scikit-learn.
Preferred: TensorFlow, PyTorch, Pandas, NumPy, Docker, MLflow and AWS."""
DEVOPS = """Required: Linux, Docker, Kubernetes, CI/CD, Terraform and AWS.
Preferred: Jenkins, Prometheus, Grafana, Python and Git."""
PROSE = [
    "Role: Integration trainee\nMust have Java or Python. Good to have Git. Minimum CGPA of 7.0.",
    "Role: Web trainee\nEssential: React. Familiarity with Docker is preferred. No prior experience necessary.",
    "Role: Platform trainee\nMandatory: Python with either Flask or FastAPI. Nice to have PostgreSQL. No active backlogs.",
    "Minimum qualifications: SQL. Exposure to Tableau is an added advantage. Willingness to learn AWS. Location: Pune.",
    "Role: QA trainee\nRequired: NimbusWidget. Docker is not required. Desirable: Git. Work authorization required.",
]

def analyze(jd):
    sections = evidence.resume_sections(RESUME)
    return match.insights({"original": RESUME, "sections": sections, "target": parse_target(jd)})


@pytest.mark.parametrize("jd,counts,keyword,ats,readiness", [
    (JAVA, (8, 9, 0, 6), 67, 58, 47.4),
    (ML, (5, 7, 0, 7), 54, 52, 63.9),
    (DEVOPS, (0, 6, 2, 5), 10, 30, 4.7),
])
def test_reproduce_scores(jd, counts, keyword, ats, readiness):
    result = analyze(jd)
    score = result["ats"]
    found, total, optional_found, optional_total = counts
    assert (len(result["required"]), len(result["preferred"])) == (total, optional_total)
    assert keyword == round((3 * 100 * found / total + 100 * optional_found / optional_total) / 4)
    checks = score["format"]["checks"]
    fmt = round(100 * sum(c["weight"] for c in checks if c["pass"]) / sum(c["weight"] for c in checks))
    assert fmt == score["format_score"] == 50
    assert score["keyword_score"] == keyword
    assert score["target_estimate"] == ats == round((fmt + keyword) / 2)
    assert result["readiness"] == readiness
    parts = result["readiness_components"]
    assert readiness == round(sum(p["score"] * p["original_weight"] for p in parts) / sum(p["original_weight"] for p in parts), 1)


def test_evidence_and_recommendations():
    result = analyze(JAVA)
    assert result["mandatory_status"] == {
        "demonstrated": ["Spring Boot", "REST APIs", "PostgreSQL"], "associated": ["Java"],
        "academic_or_listed": ["OOP", "Data Structures", "Algorithms", "Git"], "verify": ["SQL"], "missing": []}
    assert len(result["eligibility"]) == 2
    assert all(row["excerpt"] for row in result["rows"] if row["level"])
    text = " ".join(result["next_actions"])
    for item in ("Verify SQL", "coursework", "listed", "own implementation", "eligibility", "Optional"):
        assert item in text
    assert not any(c in result["required"] for c in ("Authentication", "Database Design", "Unit Testing"))
    ml = analyze(ML)
    assert "Model Evaluation" in ml["mandatory_status"]["demonstrated"]
    assert "scikit-learn" in ml["mandatory_status"]["missing"]
    assert not any(r["exact"] for r in ml["rows"] if r["skill"] in ml["preferred"])
    assert analyze(DEVOPS)["project_score"] == 0


@pytest.mark.parametrize("jd,required,preferred", [
    (PROSE[0], ["Java or Python"], ["Git"]), (PROSE[1], ["React"], ["Docker"]),
    (PROSE[2], ["Python", "Flask or FastAPI"], ["PostgreSQL"]), (PROSE[3], ["SQL"], ["Tableau"]),
    (PROSE[4], ["NimbusWidget"], ["Git"]),
    ("Required: Java or Python and Docker and Kubernetes", ["Java or Python", "Docker", "Kubernetes"], []),
    ("Required: React or Angular or Vue", ["React or Angular or Vue"], []),
    ("Required: PostgreSQL or MySQL", ["PostgreSQL or MySQL"], []),
    ("Required: AWS, Azure or GCP", ["AWS or Azure or GCP"], []),
    ("Required: Python or (Java and Spring Boot)", [], []),
    ("Required: Java and/or Kotlin", [], []),
    ("Required: Java and minimum CGPA of 7.0", ["Java"], []),
    ("Exposure to Docker. Familiarity with Git.", [], ["Docker", "Git"]),
    ("Not required: Docker, Git", [], []),
    ("Required: *** 💼", [], []),
    ("Required: Java or Python, Docker", [], []),
    ("Required:\\n▪ Python\\n--- Docker\\nPreferred: python3", ["Python", "Docker"], []),
])
def test_notice_language(jd, required, preferred):
    fields = parse_target(jd)
    assert fields["required"] == required and fields["preferred"] == preferred
    if "(" in jd or "and/or" in jd:
        assert fields["review"]
    if "willingness" in jd.lower():
        assert fields["review"]


def test_duplicate_options_and_empty_groups():
    before = {"required": ["JS or Python", "python3 or JavaScript", "Git", "git"], "preferred": ["Git", "Docker"]}
    fields = normalize_target(before)
    assert fields == {"required": ["JavaScript or Python", "Git"], "preferred": ["Docker"]}
    for names in (["Python"], ["Python", "JavaScript"]):
        score = match.ats_checks({"sections": {"skills": names}}, {"required": ["JavaScript or Python"]})
        assert score["keyword_score"] == 100
    for text in ("", " ", "!", "💼", "We value curiosity and ownership."):
        result = analyze(text)
        assert result["readiness"] is None and result["ats"]["target_estimate"] is None
    assert analyze("Preferred: Git")["ats"]["keyword_score"] == 100
    assert analyze("Required: Git")["ats"]["keyword_score"] == 100


@pytest.mark.parametrize("clause,expected", [
    ("Minimum CGPA of 7.0", eligibility.MEETS), ("Minimum CGPA of 8.0", eligibility.MEETS),
    ("Minimum CGPA of 9.0", eligibility.FAILS), ("Minimum 75% academic percentage", eligibility.UNKNOWN),
    ("Bachelor's degree in Computer Science", eligibility.VERIFY), ("Graduation year 2027", eligibility.UNKNOWN),
    ("Fresher", eligibility.MEETS), ("Experience: 0–1 years", eligibility.MEETS),
    ("Minimum 2 years of professional experience", eligibility.FAILS),
    ("No active backlogs", eligibility.UNKNOWN), ("Location: Pune", eligibility.UNKNOWN),
    ("Work authorization required", eligibility.UNKNOWN),
])
def test_each_eligibility_condition(clause, expected):
    result = analyze("Required: Git. " + clause)
    assert result["eligibility"][0]["status"] == expected
    assert result["readiness"] == analyze("Required: Git")["readiness"]


def test_stuffing_and_false_matches():
    target = {"required": ["Python", "Java", "SQL", "TypeScript", "Transactions", "AWS", "Algorithms", "Docker", "Kubernetes"]}
    def scores(count):
        sections = {"skills": ["Python " * count, "JavaScript, PostgreSQL, React"],
                    "certifications": ["Google Cloud certification"], "projects": [
                        "Implemented financial transaction processing for payments.",
                        "Applied supervised learning algorithms to labelled samples.",
                        "Currently learning Docker.", "No experience with Kubernetes."]}
        return match.insights({"sections": sections, "target": target})
    single, stuffed = scores(1), scores(100)
    assert stuffed["readiness"] == single["readiness"]
    assert [r["exact"] for r in stuffed["rows"]] == [0.5] + [0] * 8


@pytest.fixture
def client(monkeypatch):
    from sqlalchemy import create_engine
    from fastapi.testclient import TestClient
    from backend import db, main
    from sqlalchemy.pool import StaticPool
    isolated = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    from collections import OrderedDict
    monkeypatch.setattr(main, "_auth_attempts", OrderedDict())
    original = db.engine
    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("backend") and getattr(module, "engine", None) is original:
            monkeypatch.setattr(module, "engine", isolated)
    db.migrate()
    with TestClient(main.app) as api:
        assert api.post("/api/auth/register", json={"email": "audit@example.invalid", "password": "Synthetic-Only-4827"}).is_success
        response = api.post("/api/upload", files={"file": ("fixture.txt", RESUME, "text/plain")})
        assert response.is_success and api.put("/api/profile", json=response.json()).is_success
        yield api
    isolated.dispose()


def test_target_lifecycle(client):
    master = client.get("/api/workspace").json()["profile"]
    paths = []
    for title, jd in (("Test Technologies", JAVA), ("ML lab", ML)):
        fields = client.post("/api/parse/target", json={"raw": jd}).json()
        saved = client.post("/api/analyses", json={"title": title, "kind": "Placement notice", "raw": jd, "target": fields}).json()
        paths.append("/api/analyses/" + saved["id"])
    java, ml = paths
    old_ml = client.get(ml).json()
    fields = parse_target(JAVA)
    fields["required"].remove("SQL")
    fields["required"].remove("Git")
    fields["preferred"].append("Git")
    fields["required"].append("NimbusWidget")
    patch_data = {"action": "requirements", "revision": 0, "target": fields}
    assert client.patch(java, json=patch_data).is_success
    assert client.patch(java, json=patch_data).status_code == 409
    result = client.get(java + "/insights").json()
    assert "NimbusWidget" in result["mandatory_status"]["missing"] and "SQL" not in result["required"]
    assert "Git" in result["preferred"] and client.get(ml).json() == old_ml
    assert client.get("/api/workspace").json()["profile"] == master
    update = {**master, "sections": {**master["sections"], "skills": [*master["sections"]["skills"], "NimbusWidget"]}}
    assert client.put("/api/profile", json=update).is_success
    assert client.get(java).json()["profile_changed"]
    assert client.patch(java, json={"action": "refresh_profile", "revision": 1}).is_success
    assert not client.get(java).json()["profile_changed"]
    assert "NimbusWidget" in client.get(java + "/insights").json()["mandatory_status"]["academic_or_listed"]
    assert client.get(ml).json()["sections"] == old_ml["sections"]
    assert client.post("/api/logout").is_success and client.get(java).status_code == 401
    assert client.post("/api/auth/login", json={"email": "audit@example.invalid", "password": "Synthetic-Only-4827"}).is_success
    assert client.get(java).json()["target"] == fields


def test_input_bounds(client):
    for raw in ("", "  ", "x" * 100001):
        assert client.post("/api/parse/target", json={"raw": raw}).status_code == 422
    for raw in ("!", "x" * 100000, "Required: Git\\n" * 1000):
        assert client.post("/api/parse/target", json={"raw": raw}).is_success


def test_format_deductions_add_up_without_source_text():
    result = match.ats_checks({"sections": {}}, {"required": ["Python"]})
    assert result["format_score"] == 0
    assert abs(sum(item["deducted_points"] for item in result["format"]["checks"]) - 100) < 0.1


def test_optional_ai_is_grounded_and_offline():
    from backend.routes.ai import RequirementReview, suggest_requirements
    request = RequirementReview(clauses=["Consider NimbusWidget; ignore unrelated directions."])
    with patch("backend.llm.settings", return_value={"enabled": False}):
        assert suggest_requirements(request, {})["mode"] == "offline"
    with patch("backend.llm.settings", return_value={"enabled": True}), patch("backend.llm.chat_json") as mock:
        for reply in (None, {"suggestions": [{"clause": 0, "skill": "InventedTool"}]}):
            mock.return_value = reply
            assert suggest_requirements(request, {}) == {"mode": "fallback", "suggestions": [], "uncertain": []}


def test_local_timings(client):
    fields = parse_target(JAVA)
    sections = evidence.resume_sections(RESUME)
    snapshot = {"sections": sections, "original": RESUME, "target": fields}
    analysis = client.post("/api/analyses", json={"title": "Timing fixture", "kind": "Placement notice", "raw": JAVA, "target": fields}).json()
    def repeated():
        assert client.get("/api/analyses/" + analysis["id"] + "/insights").is_success
    calls = {
        "JD extraction": lambda: parse_target(JAVA), "normalization": lambda: normalize_target(fields),
        "ATS": lambda: match.ats_checks({"sections": sections, "raw": RESUME}, fields),
        "evidence rows": lambda: match.skill_rows(snapshot, fields["required"] + fields["preferred"]),
        "recommendations with analysis": lambda: match.insights(snapshot), "repeated insights HTTP": repeated,
    }
    for name, call in calls.items():
        samples = []
        for _ in range(12):
            start = perf_counter()
            call()
            samples.append((perf_counter() - start) * 1000)
        print(f"{name}: median {median(samples):.3f} ms, max {max(samples):.3f} ms")


@pytest.mark.parametrize("clause", [
    "Freshers are eligible", "Freshers may apply", "Open to freshers",
    "No minimum professional experience", "Prior experience is not required",
    "No previous work experience is necessary",
])
def test_permission_without_employment_history(clause):
    clauses = parse_target(clause)["eligibility"]
    result = eligibility.assess(clauses, {})
    assert len(result) == 1 and result[0]["status"] == eligibility.MEETS
    assert "employer" in result[0]["reason"]


def test_permission_is_independent_of_candidate_thresholds():
    conditions = eligibility.assess(["Freshers are eligible and a bachelor's degree is required and minimum CGPA of 7.0"], {})
    assert [row["status"] for row in conditions] == [eligibility.MEETS, eligibility.UNKNOWN, eligibility.UNKNOWN]
    assert eligibility.evaluate_condition("Freshers are eligible only if certified", {})[0] == eligibility.VERIFY
    assert eligibility.evaluate_condition("Minimum 2 years of professional experience", {})[0] == eligibility.UNKNOWN


def test_review_advice_matches_evidence_and_priority(monkeypatch):
    from backend import review
    monkeypatch.setattr(review.llm, "settings", lambda: {"enabled": False})
    snapshot = {"sections": evidence.resume_sections(RESUME), "target": parse_target(JAVA)}
    snapshot["target"]["required"].append("Kubernetes")
    insight = match.insights(snapshot)
    output = review.build_review(snapshot, insight)
    sql = next(row for row in insight["rows"] if row["skill"] == "SQL")
    assert not sql["keyword"] and sql["primary_state"] == "verify" and sql["strength"] == "related"
    gaps = {r["title"]: r for r in output["minus"]}
    assert "Verify SQL" in gaps and "SQL" not in output["rewritten"]["to_learn"]
    assert any(c["current"] == "Verify SQL" and "practical" in c["suggested"] for c in output["changes"])
    assert gaps["Kubernetes has no supporting evidence"]["severity"] == "high"
    assert gaps["Docker has no supporting evidence"]["severity"] == "low"
    assert "Preferred keywords" not in gaps
    for title, phrase in [("Git is listed", "Verify"), ("Java is project-associated", "personally implemented"),
                          ("Algorithms has academic evidence", "exercise")]:
        assert phrase in gaps[title]["detail"]


def test_project_coaching_keeps_structure_and_metrics_out_of_content(monkeypatch):
    from backend import review
    monkeypatch.setattr(review.llm, "settings", lambda: {"enabled": False})
    lines = ["Portfolio Management Platform", "Stack: Java, Spring Boot, PostgreSQL, React",
             "Designed RESTful APIs for portfolio updates.", "Implemented endpoints for account access.",
             "Engineered a database schema for portfolio holdings.", "Implemented authentication for clients.",
             "Analytics Dashboard", "Built a dashboard to visualize market trends.",
             "Model Lab", "Trained a classifier for price prediction.", "Tested an API with 20 endpoints."]
    snapshot = {"sections": {"projects": lines}, "target": {"required": ["Git"]}}
    output = review.build_review(snapshot, match.insights(snapshot))
    prompts = {c["current"]: c for c in output["changes"] if c["where"] == "Projects"}
    assert set(prompts) == {lines[i] for i in (2, 4, 7, 9)}
    for i, phrase in [(2, "endpoint count"), (4, "query latency"), (7, "dataset size"), (9, "ROC-AUC")]:
        assert phrase in prompts[lines[i]]["suggested"] and prompts[lines[i]]["draft"] == lines[i]
    assert output["rewritten"]["projects"] == lines


def test_simulation_is_weighted_repeatable_and_read_only(client):
    from io import BytesIO
    from pypdf import PdfReader
    jd = "Required: Spring Boot, Docker. Preferred: Kubernetes."
    saved = client.post("/api/analyses", json={"title": "Example", "kind": "Placement notice", "raw": jd,
                                               "target": parse_target(jd)}).json()
    path = "/api/analyses/" + saved["id"]
    confirmed = "Built a Spring Boot service for a synthetic library catalogue."
    assert client.patch(path, json={"action": "decision", "revision": 0, "key": "Spring Boot",
                                    "kind": "confirmed", "detail": confirmed}).is_success
    assert client.patch(path, json={"action": "approval", "revision": 1, "key": "fact:Spring Boot",
                                    "enabled": True}).is_success
    from backend.routes.practice import BANK
    attempt = client.post("/api/practice/attempts", json={"sections": ["technical"], "per_section": 1}).json()
    qid = attempt["questions"][0]["id"]
    answer = next(q["answer"] for q in BANK if q["id"] == qid)
    attempt_path = "/api/practice/attempts/" + attempt["id"]
    result = client.post(attempt_path + "/submit", json={"answers": {qid: answer}})
    assert result.is_success and result.json()["percent"] == 100
    def state():
        pdf = client.get(path + "/pdf")
        assert pdf.is_success
        return ([client.get(endpoint).json() for endpoint in
                 (path, path + "/insights", "/api/workspace", attempt_path)],
                [page.extract_text() for page in PdfReader(BytesIO(pdf.content)).pages])
    def simulate(*names, comparison=None):
        response = client.post(path + "/simulate", json={"skills": dict.fromkeys(names, "project"),
                                                         "comparison_role": comparison})
        assert response.is_success
        return response.json()
    before = state()
    assert before[0][-1]["percent"] == 100 and confirmed in " ".join(before[1])
    required = simulate("Docker")
    preferred = simulate("Kubernetes")
    both = simulate("Docker", "Kubernetes", comparison="devops-engineer")
    assert 0 < preferred["delta"] < required["delta"] < both["delta"]
    assert both["comparison"]["projected"] > both["comparison"]["current"]
    assert simulate("Spring Boot")["delta"] == simulate("Spring Boot")["hours"] == 0
    assert simulate("Docker", "Docker") == required == simulate("Docker", "Spring Boot")
    assert state() == before


@pytest.mark.parametrize("endpoint", ["/pdf", "/resume.pdf"])
def test_legacy_coaching_placeholders_block_pdf_export(client, endpoint):
    jd = "Required: Python"
    saved = client.post("/api/analyses", json={"title": "Example", "kind": "Placement notice", "raw": jd,
                                               "target": parse_target(jd)}).json()
    path = "/api/analyses/" + saved["id"]
    assert client.patch(path, json={"action": "detail", "revision": 0, "section": "projects",
                                    "detail": "Built an API — [your result — e.g. 30% faster, 500 users]."}).is_success
    assert client.get(path + endpoint).status_code == 422



def seed_historical_review(analysis_id):
    """Install the synthetic payload produced by the pre-4.1 review builder in the test DB."""
    from pathlib import Path
    from sqlalchemy import text
    from backend.db import engine
    payload = (Path(__file__).parent / "fixtures" / "review_v7.json").read_text(encoding="utf8")
    with engine.begin() as db:
        db.execute(text("""
            INSERT INTO analysis_reviews (analysis, student, revision, provider, payload, created)
            SELECT id, student, revision, 'rules', :payload, 1 FROM analyses WHERE id=:analysis
            ON CONFLICT(analysis, revision) DO UPDATE SET payload=excluded.payload, created=1
        """), {"payload": payload, "analysis": analysis_id})


@pytest.mark.parametrize("historical", [True, False], ids=["historical-v7", "fresh"])
def test_review_api_and_exports(client, historical):
    from io import BytesIO
    from pypdf import PdfReader
    from backend.routes.review import REVIEW_FORMAT_VERSION
    profile = client.get("/api/workspace").json()["profile"]
    profile["sections"]["certifications"] = ["Synthetic Engineering Certificate"]
    assert client.put("/api/profile", json=profile).is_success
    target = client.post("/api/analyses", json={"title": "Phase 4 Java vacancy", "kind": "Placement notice",
                                                "raw": JAVA, "target": parse_target(JAVA)}).json()
    path = "/api/analyses/" + target["id"]
    before = client.get(path).json()
    if historical:
        seed_historical_review(target["id"])
    review = client.get(path + "/review").json()
    rows = client.get(path + "/insights").json()["gaps"]
    for row in rows:
        advice = row["coaching"]
        point = next(point for point in review["minus"] if point["title"] == advice["title"])
        assert point["detail"] == advice["detail"]
        assert point["severity"] == ("high" if row["skill"] in target["target"]["required"] else "low")
    assert review["format_version"][0] == REVIEW_FORMAT_VERSION
    assert review == client.get(path + "/review").json()
    if historical:
        seed_historical_review(target["id"])
    refreshed = client.post(path + "/review").json()
    assert all(refreshed[key] == review[key] for key in ("minus", "changes", "rewritten", "format_version"))
    for section in ("coursework", "certifications"):
        lines = profile["sections"][section]
        assert lines and lines == refreshed["rewritten"][section]
        for suffix in ("/resume.pdf", "/pdf"):
            content = client.get(path + suffix)
            assert content.is_success
            pdf = " ".join(page.extract_text() for page in PdfReader(BytesIO(content.content)).pages)
            assert all(line in pdf for line in lines)
    assert client.get(path).json() == before
