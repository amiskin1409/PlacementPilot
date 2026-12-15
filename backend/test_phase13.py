"""Release regressions using synthetic documents and per-test accounts."""
from io import BytesIO

from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas

from backend import eligibility
from backend.documents import page_text, reviewed_pdf_pages
from backend.requirements_parser import parse_target
from backend.test_phase4 import client


def test_reviewed_pdf_repairs_prose_and_preserves_contact():
    data = BytesIO()
    pdf = Canvas(data)
    pdf.drawString(40, 700, "BuiltwithFastAPIandPostgreSQL")
    pdf.drawString(40, 675, "https://example.invalid/assetallocation")
    pdf.save()
    raw = page_text(PdfReader(BytesIO(data.getvalue())).pages[0])
    for columns in ([], [1]):
        reviewed, = reviewed_pdf_pages(data.getvalue(), [raw], columns)
        assert "Built with FastAPI and PostgreSQL" in reviewed
        assert "https://example.invalid/assetallocation" in reviewed


def test_waived_list_and_restricted_experience_waiver():
    waiver = "Docker and Kubernetes are not required."
    restricted = "Prior experience is not required, but only for interns."
    fields = parse_target(f"{waiver} Required: Git. {restricted}")
    assert fields["required"] == ["Git"]
    assert fields["review"] == [waiver]
    assert fields["eligibility"] == [restricted]
    assert eligibility.assess(fields["eligibility"], {})[0]["status"] == eligibility.VERIFY
    assert parse_target("Not required:\nDocker\nKubernetes\nRequired: Git")["required"] == ["Git"]
    assert parse_target("Docker and Kubernetes are not required and Git is required.")["required"] == ["Git"]


def test_fresher_range_and_degree_explain_distinct_facts():
    clause = "Experience: Fresher / 0–1 years."
    status, reason = eligibility.evaluate_condition(clause, {})
    assert status == eligibility.UNKNOWN and "includes freshers" in reason
    facts = {"experience": ["No professional experience."],
             "education": ["Currently pursuing a Bachelor of Science in Computer Science."]}
    assert eligibility.evaluate_condition(clause, facts)[0] == eligibility.MEETS
    degree = "Bachelor's degree in Computer Science or related discipline"
    status, reason = eligibility.evaluate_condition(degree, facts)
    assert status == eligibility.VERIFY and "Computer Science" in reason and "completion" in reason
    facts["education"] = ["Earned a Bachelor of Science in Computer Science."]
    assert eligibility.evaluate_condition(degree, facts)[0] == eligibility.MEETS
    facts["education"] = ["Completed coursework towards a bachelor’s degree in Computer Science."]
    assert eligibility.evaluate_condition(degree, facts)[0] == eligibility.VERIFY


def test_exclusions_do_not_pass_positive_threshold_checks():
    facts = {"education": ["Overall percentage: 85%"], "experience": ["No professional experience"]}
    assert eligibility.evaluate_condition("At most 75% overall percentage", facts)[0] == eligibility.VERIFY
    assert eligibility.evaluate_condition("This role is not open to freshers", facts)[0] == eligibility.VERIFY


def test_simulator_uses_saved_exercise_cost_and_shared_prerequisites(client):
    jd = "Required: Next.js, JUnit, Hibernate."
    saved = client.post("/api/analyses", json={"title": "Synthetic target", "kind": "Placement notice",
                                               "raw": jd, "target": parse_target(jd)}).json()
    path = "/api/analyses/" + saved["id"]
    facts = client.get(path + "/insights").json()
    for hours in (5, 20, 40):
        prefs = {"revision": 0, "hours": hours, "days": 7, "effort": {"Next.js": 4, "JUnit": 2}}
        response = client.post(path + "/preparation", json=prefs)
        assert response.is_success
        assert client.get(path + "/preparation").json()["preferences"]["hours"] == hours
        for plan in response.json()["plans"]:
            simulation = client.post(path + "/simulate", json={"skills": dict.fromkeys(plan["selected"], "project")})
            assert simulation.is_success
            assert simulation.json()["hours"] == plan["hours"] <= hours
            assert simulation.json()["projected"] == plan["projected"]
    assert client.get(path + "/insights").json() == facts
