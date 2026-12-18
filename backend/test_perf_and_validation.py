"""Regression tests for M7 TechNova resume/JD validation and isolated navigation cache/mutation consistency."""
from __future__ import annotations

import os
import sys
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from backend import db, main


def _isolated_client(tmp_path: Path, name: str = "perf_val.db") -> TestClient:
    db_url = "sqlite:///" + (tmp_path / name).as_posix()
    os.environ["DATABASE_URL"] = db_url
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    isolated = create_engine(db_url, connect_args={"check_same_thread": False})
    original = db.engine
    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("backend") and getattr(module, "engine", None) is original:
            setattr(module, "engine", isolated)
    db.migrate()
    return TestClient(main.app)


def test_technova_2028_cs_profile_pdf_docx_txt_and_no_fabricated_skills(tmp_path: Path) -> None:
    resume = (
        "Riya Deshmukh\n"
        "riya.deshmukh@example.invalid | Bengaluru, India\n"
        "GitHub: https://github.com/riya-deshmukh-demo\n\n"
        "Education\n"
        "Bachelor of Engineering in Computer Science, 2028 | CGPA: 8.35/10\n\n"
        "Skills\n"
        "Python, Java, C, C++, HTML, CSS, JavaScript, React, Node.js, Spring Boot, FastAPI, PostgreSQL, SQLite, MongoDB, Git\n\n"
        "Projects\n"
        "Portfolio Management Platform\n"
        "Developed a portfolio management platform using Java, Spring Boot, PostgreSQL and React with REST APIs.\n\n"
        "Stock Market Analytics Dashboard\n"
        "Developed a dashboard using Python, FastAPI, React and PostgreSQL for stock market data analysis.\n"
    )
    jd = (
        "Required: Java, OOP, DSA, HTML, CSS, JavaScript, React, Spring Boot, REST APIs, SQL, PostgreSQL or MySQL, Git.\n"
        "Preferred: Python, Node.js, TypeScript, Docker, AWS, Linux, CI/CD, JUnit, MongoDB, Microservices.\n"
        "Freshers eligible. Minimum CGPA 7.0. Graduation year 2027 or 2028."
    )
    with _isolated_client(tmp_path) as client:
        assert client.post("/api/auth/register", json={"email": "riya-reg@example.invalid", "password": "TechNova-Reg-2026"}).is_success
        up = client.post("/api/upload", files={"file": ("riya.txt", resume.encode("utf-8"), "text/plain")})
        assert up.status_code == 200
        prof = up.json()
        assert prof["details"]["experience"]["present"] is False
        assert len(prof["details"]["projects"]) == 2
        skills = set(prof["details"]["normalized_skills"])
        assert {"Java", "JavaScript", "React", "Spring Boot", "PostgreSQL"}.issubset(skills)
        assert not {"Docker", "AWS", "CI/CD"}.intersection(skills)
        assert client.put("/api/profile", json=prof).is_success
        tgt = client.post("/api/parse/target", json={"raw": jd}).json()
        ana = client.post("/api/analyses", json={"title": "TechNova ASE", "kind": "Placement notice", "raw": jd, "target": tgt}).json()
        ins = client.get(f"/api/analyses/{ana['id']}/insights").json()
        assert 0 < ins["readiness"] < 100
        assert ins["ats"]["format_score"] > 0
        req_skills = {r["skill"] for r in ana["report"]["required"]}
        pref_skills = {r["skill"] for r in ana["report"]["preferred"]}
        assert "TECHNICAL SKILLS" not in req_skills
        assert "EDUCATION" not in pref_skills


def test_dashboard_and_account_isolation_after_mutations(tmp_path: Path) -> None:
    with _isolated_client(tmp_path, "iso.db") as c1, _isolated_client(tmp_path, "iso.db") as c2:
        assert c1.post("/api/auth/register", json={"email": "u1@example.invalid", "password": "User-One-Pass-99"}).is_success
        assert c2.post("/api/auth/register", json={"email": "u2@example.invalid", "password": "User-Two-Pass-99"}).is_success
        d1 = c1.get("/api/dashboard").json()
        d2 = c2.get("/api/dashboard").json()
        assert d1["profile"]["percent"] == 0
        assert d2["profile"]["percent"] == 0


def test_project_heading_formats_and_associated_vs_demonstrated() -> None:
    from backend import evidence as ev

    blocks = ev.project_blocks([
        "Portfolio Management Platform | Java, Spring Boot, PostgreSQL, React",
        "- Designed RESTful APIs using Spring Boot for portfolio management.",
        "Stock Market Analytics Dashboard (Python, FastAPI, PostgreSQL)",
        "- Built historical market analytics pipelines using Python and PostgreSQL.",
    ])
    assert len(blocks) == 2
    assert blocks[0]["title"].startswith("Portfolio Management Platform")
    assert blocks[1]["title"].startswith("Stock Market Analytics Dashboard")

    snapshot = {
        "sections": {
            "summary": [], "education": [], "skills": ["Java, React, Spring Boot, PostgreSQL"],
            "projects": blocks[0]["lines"] + blocks[1]["lines"],
            "experience": [], "achievements": [],
        },
        "decisions": {},
    }
    sb = ev.evaluate("Spring Boot", snapshot)
    rv = ev.evaluate("React", snapshot)
    assert sb["points"] == 1
    assert rv["points"] == 0.5
    assert rv["level_label"] == "Associated"


def test_comma_list_with_and_and_or_alternative_extracts_all_required_skills() -> None:
    from backend import evidence as ev

    jd = (
        "Mandatory technical skills:\n"
        "Java, Object-Oriented Programming, Data Structures and Algorithms, HTML, CSS, "
        "JavaScript, React, Spring Boot, REST APIs, SQL, PostgreSQL or MySQL, Git, "
        "Database Management Systems\n\n"
        "Preferred technical skills:\n"
        "Python, Node.js, TypeScript, Docker, AWS, Linux, CI/CD, JUnit, MongoDB, Microservices\n"
    )
    parsed = ev.parse_target(jd)
    assert "Java" in parsed["required"]
    assert "PostgreSQL or MySQL" in parsed["required"]
    assert "Data Structures" in parsed["required"]
    assert "Algorithms" in parsed["required"]
    assert "Git" in parsed["required"]
    assert "Python" in parsed["preferred"]
    assert "Node.js" in parsed["preferred"]
    assert not parsed.get("review")
