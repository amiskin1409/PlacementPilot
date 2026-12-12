"""Anonymized Phase 1 parsing regressions.

Every fixture is synthetic. No candidate résumé, name, email or employer is
stored in this repository.
"""
from io import BytesIO

from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas

from backend import catalog, evidence, match
from backend.documents import page_text, repair_word_gaps, reviewed_pdf_pages


def test_degree_and_cgpa_group_under_institution_after_certifications():
    # The degree and CGPA export after the certificates heading, which used to
    # leave them in the credentials block.
    raw = (
        "Synthetic Applicant\n"
        "Education\n"
        "Bangalore Institute of Technology\n"
        "Bengaluru, Karnataka\n"
        "Certifications\n"
        "AWS Certified Cloud Practitioner - Amazon Web Services, 2024\n"
        "Bachelor of Engineering in Computer Science\n"
        "CGPA: 8.35/10\n"
    )
    sections = evidence.resume_sections(raw)
    details = evidence.profile_details(sections)

    assert sections["certifications"] == [
        "AWS Certified Cloud Practitioner - Amazon Web Services, 2024"
    ]
    assert not any("Bachelor" in line or "CGPA" in line for line in sections["certifications"])
    entry = next(item for item in details["education"]
                 if item["institution"] == "Bangalore Institute of Technology")
    assert "Bachelor of Engineering in Computer Science" in entry["degree"]
    assert "8.35/10" in entry["score"]


def test_relevant_coursework_stays_academic_not_a_project():
    raw = (
        "Projects\n"
        "Campus Library Tracker\n"
        "Built a Python tracker for a library.\n"
        "Education\n"
        "Synthetic University\n"
        "Relevant Coursework: Data Structures, OOP, Operating Systems, DBMS\n"
    )
    sections = evidence.resume_sections(raw)
    details = evidence.profile_details(sections)

    assert details["coursework"] == ["Data Structures", "OOP", "Operating Systems", "DBMS"]
    assert any(item["coursework"] for item in details["education"])
    assert all("Data Structures" not in line for line in sections["projects"])


def test_required_normalization_spellings_are_canonical():
    cases = {
        "fastAPI": "FastAPI",
        "scikit-lean": "Scikit-learn",
        "SQLlite": "SQLite",
        "postgresSQL": "PostgreSQL",
        "flask": "Flask",
        "C/C++": "C and C++",
    }
    for raw, expected in cases.items():
        assert catalog.canonical(raw) == expected
    assert catalog.skills_in("C/C++") == ["C", "C++"]
    assert catalog.mentions("C and C++", "Skills: C/C++")

    sections = evidence.resume_sections(
        "Skills\nPython, fastAPI, scikit-lean, SQLlite, postgresSQL, flask, C/C++\n"
    )
    details = evidence.profile_details(sections)
    assert details["normalized_skills"] == [
        "Python", "FastAPI", "Scikit-learn", "SQLite", "PostgreSQL", "Flask", "C", "C++"
    ]

    # ATS, evidence and gap checks read the same canonical identity.
    profile = {"raw": "Skills\nSQLlite, postgresSQL", "sections": {"skills": ["SQLlite", "postgresSQL"]}}
    ats = match.ats_checks(profile, {"required": ["SQLite", "PostgreSQL"]})
    assert ats["keyword_score"] == 100
    snapshot = {"sections": {"skills": ["SQLlite"]}, "target": {"required": ["SQLite"]},
                "decisions": {}}
    row = evidence.evaluate("SQLite", snapshot)
    assert row["level"] > 0 and row["verification"] == "source text"


def test_jammed_pdf_words_are_repaired_without_splitting_technologies():
    jammed = (
        "Implementedportfolioanalyticsincludingprofit/losscalculation,"
        "assetallocation,andhistoricalperformancetracking."
    )
    repaired = repair_word_gaps(jammed)
    assert repaired.startswith("Implemented portfolio analytics including profit/loss")
    assert "asset allocation" in repaired and "historical performance tracking." in repaired
    for term in ("PostgreSQL", "FastAPI", "JavaScript", "scikit-learn"):
        assert term in repair_word_gaps(f"Builtwith{term}andPostgreSQL")

    # Coordinate extraction turns separately positioned words back into one row.
    buffer = BytesIO()
    pdf = Canvas(buffer)
    pdf.setFont("Helvetica", 10)
    x = 40.0
    for word in "Implemented portfolio analytics including profit/loss calculation".split():
        pdf.drawString(x, 700, word)
        x += pdf.stringWidth(word, "Helvetica", 10) + pdf.stringWidth(" ", "Helvetica", 10)
    pdf.save()
    data = buffer.getvalue()
    original = page_text(PdfReader(BytesIO(data)).pages[0])
    reviewed = reviewed_pdf_pages(data, [original], [])[0]
    assert "Implemented portfolio analytics including profit/loss calculation" in reviewed


def test_certifications_have_title_issuer_and_date_and_stay_separate():
    raw = (
        "Education\n"
        "Synthetic Institute of Technology\n"
        "B.Tech in Computer Science, 2026\n"
        "Certifications\n"
        "AWS Certified Cloud Practitioner - Amazon Web Services, 2024\n"
        "Google Data Analytics Certificate | Coursera | Jan 2025\n"
        "Achievements\n"
        "Won the campus coding contest\n"
    )
    sections = evidence.resume_sections(raw)
    details = evidence.profile_details(sections)

    assert len(details["certifications"]) == 2
    first, second = details["certifications"]
    assert first["title"] == "AWS Certified Cloud Practitioner"
    assert first["issuer"] == "Amazon Web Services"
    assert first["date"] == "2024"
    assert second["issuer"] == "Coursera" and second["date"] == "Jan 2025"
    assert sections["achievements"] == ["Won the campus coding contest"]
    assert all("B.Tech" not in item["title"] for item in details["certifications"])


def test_skills_are_grouped_and_keep_their_evidence_source():
    raw = (
        "Skills\n"
        "Python, FastAPI, SQLite, React, Scikit-learn, Docker\n"
        "Projects\n"
        "Campus Analytics\n"
        "Stack: Python, PostgreSQL\n"
        "Built a Python FastAPI service backed by PostgreSQL for 500 students.\n"
    )
    sections = evidence.resume_sections(raw)
    details = evidence.profile_details(sections)
    groups = details["skills"]

    assert "Python" in groups["languages"]
    assert "React" in groups["frontend"]
    assert "FastAPI" in groups["backend"]
    assert {"SQLite", "PostgreSQL"} <= set(groups["databases"])
    assert "Scikit-learn" in groups["ml"]
    assert "Docker" in groups["tools"]

    assert "PostgreSQL" in details["skill_evidence"]["project"]
    assert "FastAPI" in details["skill_evidence"]["demonstrated"]
    assert "React" in details["skill_evidence"]["listed"]
    assert "React" not in details["skill_evidence"]["demonstrated"]


def test_no_fabricated_summary_and_no_employment_from_academic_projects(monkeypatch):
    raw = (
        "Synthetic Applicant\n"
        "synthetic@example.com\n"
        "Education\n"
        "Synthetic University\n"
        "Projects\n"
        "Campus Library Tracker\n"
        "Built a Python tracker for a library.\n"
    )
    sections = evidence.resume_sections(raw)
    details = evidence.profile_details(sections)

    assert details["summary"]["present"] is False
    assert details["summary"]["lines"] == []
    assert "No professional summary" in details["summary"]["empty_message"]
    assert details["summary"]["header"] == ["Synthetic Applicant", "synthetic@example.com"]
    assert details["experience"]["present"] is False
    assert "not employment" in details["experience"]["empty_message"]
    assert [item["title"] for item in details["projects"]] == ["Campus Library Tracker"]

    for name in ("OPENAI_API_KEY", "LLM_API_KEY", "LLM_BASE_URL", "OPENAI_BASE_URL"):
        monkeypatch.delenv(name, raising=False)
    assert evidence.summary_suggestion(sections) is None


def test_ai_summary_is_only_a_suggestion_and_cannot_invent_skills(monkeypatch):
    from backend import llm

    sections = {"skills": ["Python"], "projects": ["Built a Python tracker."],
                "summary": [], "experience": [], "education": []}
    monkeypatch.setattr(llm, "settings", lambda: {"enabled": True})
    monkeypatch.setattr(llm, "chat_json", lambda *args, **kwargs: {"summary": "Expert in Kubernetes."})
    assert evidence.summary_suggestion(sections) is None

    monkeypatch.setattr(llm, "chat_json",
                        lambda *args, **kwargs: {"summary": "Python student who builds small tools."})
    suggestion = evidence.summary_suggestion(sections)
    assert suggestion["requires_approval"] is True
    assert suggestion["label"].startswith("AI suggestion")
    assert suggestion["text"].startswith("Python student")
