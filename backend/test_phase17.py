"""Phase 17 regression tests: placement assistant, resume versions, 3-role comparison, and bond eligibility."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from backend import db, eligibility, main


def _client(tmp_path: Path, name: str = "p17.db") -> TestClient:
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


def test_assistant_versions_and_compare_roles_with_isolation(tmp_path):
    resume = (
        "Aarav Kulkarni\nBengaluru, India | aarav@example.invalid\n"
        "EDUCATION\nB.Tech Computer Science, 2026\n"
        "SKILLS\nPython, FastAPI, SQL, PostgreSQL, React, Git\n"
        "PROJECTS\nPortfolio Platform\n- Built FastAPI and PostgreSQL API with React dashboard.\n"
    )
    with _client(tmp_path) as c1, _client(tmp_path) as c2:
        assert c1.post("/api/auth/register", json={"email": "p17-a@example.invalid", "password": "Synthetic-Pass-1717"}).is_success
        assert c2.post("/api/auth/register", json={"email": "p17-b@example.invalid", "password": "Synthetic-Pass-1717"}).is_success

        # Empty profile assistant guidance
        empty_ans = c1.post("/api/assistant", json={"question": "What should I study today?"}).json()
        assert "Prepare" in empty_ans["answer"]

        up = c1.post("/api/upload", files={"file": ("r.txt", resume.encode(), "text/plain")}).json()
        assert c1.put("/api/profile", json=up).is_success

        # Save named resume version & check cross-user isolation
        ver = c1.post("/api/profile/versions", json={"name": "Backend v1", "profile": up})
        assert ver.status_code == 200
        vid = ver.json()["id"]
        assert len(c1.get("/api/profile/versions").json()["items"]) == 1
        assert len(c2.get("/api/profile/versions").json()["items"]) == 0
        assert c2.delete(f"/api/profile/versions/{vid}").status_code == 404

        # 3-role comparison
        cmp_res = c1.post("/api/profile/compare-roles", json={"role_ids": ["software-engineer", "backend-developer", "data-analyst"]})
        assert cmp_res.status_code == 200
        roles = cmp_res.json()["roles"]
        assert len(roles) == 3
        assert all("readiness" in r and "transferable" in r and "missing" in r for r in roles)
        assert c1.post("/api/profile/compare-roles", json={"role_ids": ["nonexistent-role"]}).status_code == 404

        # Assistant intents offline
        for q in (
            "Which role suits me best?",
            "Why is my readiness score low?",
            "Which upcoming deadlines should I prioritize?",
            "What should I practice before my interview?",
            "Which projects should I highlight?",
        ):
            ans = c1.post("/api/assistant", json={"question": q})
            assert ans.status_code == 200
            body = ans.json()
            assert body["provider"] == "rules"
            assert len(body["answer"]) > 10
            assert len(body["links"]) >= 1

        # Clean up version & account deletion
        assert c1.delete(f"/api/profile/versions/{vid}").status_code == 200
        assert c1.request("DELETE", "/api/account", json={"password": "Synthetic-Pass-1717"}).status_code == 200


def test_eligibility_detects_service_bond():
    status, reason = eligibility.evaluate_condition("2 year service bond required.", {"education": [], "experience": []})
    assert status == eligibility.VERIFY
    assert "bond" in reason.lower()
