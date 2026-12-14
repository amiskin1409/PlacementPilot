"""Synthetic fixtures. No candidate records or network access required."""
from io import BytesIO

from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas

from backend import evidence, match
from backend.documents import page_text
from backend.metrics import measurements


def synthetic_pdf():
    buffer = BytesIO()
    pdf = Canvas(buffer)
    columns = [
        (42, ["Skills", "Python, SQL", "Education", "Synthetic University"]),
        (322, ["Projects", "Library Index", "Stack: Python, NimbusWidget",
               "- Built a Python index to retrieve docu-", "ments across collections.",
               "Usage Monitor", "Stack: SQL", "- Built a SQL report for weekly usage",
               "across departments", "Queue Service", "Stack: FastAPI",
               "- Implemented a FastAPI service for queue management."]),
    ]
    for index in range(max(len(lines) for _, lines in columns)):
        for x, lines in columns:
            if index < len(lines):
                pdf.drawString(x, 780 - 16 * index, lines[index])
    pdf.save()
    return buffer.getvalue()


def test_three_projects_in_two_column_pdf():
    raw = page_text(PdfReader(BytesIO(synthetic_pdf())).pages[0])
    blocks = evidence.project_blocks(evidence.resume_sections(raw)["projects"])
    assert [b["title"] for b in blocks] == ["Library Index", "Usage Monitor", "Queue Service"]
    assert "documents across collections." in " ".join(blocks[0]["lines"])
    assert "NimbusWidget" in evidence.describe_project(blocks[0])["technologies"]


def test_deleted_skill_stays_deleted():
    profile = {"raw": "Python, SQL", "sections": {"skills": ["SQL"]}}
    assert match.job_fit(profile, {"skills": ["Python"]})["missing"] == ["Python"]
    assert match.ats_checks(profile, {"required": ["Python"]})["keyword_score"] == 0


def test_portfolio_requires_a_destination():
    def passes(text):
        return next(c["pass"] for c in match.ats_checks({"raw": text})["checks"] if c["key"] == "links")
    assert not passes("GitHub Portfolio")
    assert not passes("https://github.com/")
    assert passes("https://github.com/example/project")


def test_academic_marks_are_not_impact():
    assert not measurements("Achieved 91% in final exams in 2024.")
    assert measurements("Reduced latency by 28% in 2024.")


def test_bullets_in_one_project_do_not_multiply_project_score():
    line = "Built a Python inventory service for campus clubs."
    def score(lines):
        return match.insights({"sections": {"projects": ["Inventory", *lines]},
                               "target": {"required": ["Python"]}})["project_score"]
    assert score([line]) == score([line] * 4) > 0


def test_top_five_are_ranked_by_readiness():
    ranking = match.role_fit_breakdown({"sections": {"skills": ["React", "Node.js"]}})
    top = ranking["recommendations"]
    assert len(top) == 5
    assert [r["readiness"] for r in top] == sorted((r["readiness"] for r in top), reverse=True)
    assert all(r["explanation"] for r in top)


def test_dashboard_checks_the_reviewed_link_and_distinct_projects():
    from backend.routes.dashboard import completeness
    profile = {"raw": "Portfolio", "sections": {"projects": ["Library",
               "Built a Python library inventory for student volunteers.",
               "Implemented daily inventory exports for library staff."]}}
    checks = {item["label"]: item["pass"] for item in completeness(profile)["checks"]}
    assert not checks["Portfolio or code link"]
    assert not checks["Two concrete projects"]


def test_coordinate_based_layout_deduction():
    pages = []
    raw = page_text(PdfReader(BytesIO(synthetic_pdf())).pages[0], pages)
    assert pages == [1]
    result = match.ats_checks({"raw": raw, "sections": evidence.resume_sections(raw), "column_pages": pages})
    layout = next(item for item in result["checks"] if item["key"] == "layout")
    assert not layout["pass"] and "pages [1]" in layout["detail"]


def test_provider_timeout_and_private_fallback(monkeypatch, caplog):
    import httpx
    from backend import llm

    def timeout(*args, **kwargs):
        assert 0 < kwargs["timeout"] <= 20
        raise httpx.ReadTimeout("synthetic private prompt")

    monkeypatch.setenv("LLM_BASE_URL", "https://synthetic.invalid")
    monkeypatch.setattr(httpx, "stream", timeout)
    assert llm.chat_json("test", "synthetic private prompt") is None
    assert "provider_fallback" in caplog.text
    assert "synthetic private prompt" not in caplog.text


def test_verified_answers_exclude_retries_and_late_submissions():
    import json
    from backend.routes.insights import verified_answers
    row = {"id": "one", "topic": "Java", "section": "technical", "is_correct": True}
    attempts = [{"review": [row, {**row, "id": "two", "is_correct": False}]},
                {"review": [row, {**row, "id": "two"}]},
                {"late": True, "review": [{**row, "id": "three"}]}]
    assert verified_answers(map(json.dumps, attempts)) == {"Java": 1}


def test_pdf_font_runs_separate_title_and_stack():
    from backend.documents import restore_fragment_spacing
    lines = "Projects\nArchive IndexPython, SQL\n•Built a Python service.\nRELEV ANT COURSEWORK\nNetworks"
    fragments = [(40, 200, "Archive Index"), (290, 200, "Python, SQL")]
    sections = evidence.resume_sections(restore_fragment_spacing(lines, fragments))
    assert sections["projects"] == ["Archive Index", "Stack: Python, SQL", "• Built a Python service."]
    assert sections["coursework"] == ["Networks"]


def test_embedded_portfolio_link_is_recoverable_and_removable():
    data = BytesIO()
    pdf = Canvas(data)
    pdf.drawString(20, 300, "GitHub")
    destination = "https://github.com/example/synthetic"
    pdf.linkURL(destination, (20, 300, 65, 316))
    pdf.save()
    raw = page_text(PdfReader(BytesIO(data.getvalue())).pages[0])
    assert destination in raw
    assert evidence.has_portfolio_url(raw)
    assert not evidence.has_portfolio_url(match.reviewed_text({"raw": raw, "sections": {"summary": ["GitHub"]}}))
