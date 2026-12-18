"""Phase 15A optional-AI grounded contracts and caching."""
from contextlib import nullcontext
import json
from unittest.mock import patch

import httpx
import pytest

from backend import llm, preparation
from backend.routes import ai as ai_routes
from backend.test_phase4 import JAVA, client, parse_target


def test_json_object_parsing_markdown_invalid_and_incomplete():
    assert llm.parse_json_object('```json\n{"order": [1, 0]}\n```') == {"order": [1, 0]}
    assert llm.parse_json_object('```\n{"edits": [0]}\n```') == {"edits": [0]}
    assert llm.parse_json_object('{"edits": [0]}') == {"edits": [0]}
    assert llm.parse_json_object("not json") is None
    assert llm.parse_json_object('```json\n{"edits": [0]}') is None
    assert llm.parse_json_object('[]') is None
    assert llm.parse_json_object("") is None


def test_chat_json_accepts_fenced_object_and_retries_without_schema(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("LLM_MODEL", "qwen2.5:1.5b")
    request = httpx.Request("POST", "http://127.0.0.1:11434/v1/chat/completions")

    def response(status, content=None):
        body = {"choices": [{"message": {"content": content}}]} if content is not None else {}
        return nullcontext(httpx.Response(status, request=request, json=body))

    with patch.object(httpx, "stream", return_value=response(
            200, '```json\n{"edits": [0]}\n```')) as call:
        assert llm.chat_json("system", "fixture", schema=llm.IndexChoices.model_json_schema()) == {"edits": [0]}
        assert call.call_count == 1
    with patch.object(httpx, "stream", return_value=response(
            200, '{"edits": [1]}')) as call:
        assert llm.chat_json("system", "fixture") == {"edits": [1]}
        assert call.call_count == 1
    with patch.object(httpx, "stream", return_value=response(
            200, '```json\n{"edits": [0]')) as call:
        assert llm.chat_json("system", "fixture") is None
        assert call.call_count == 1
    replies = [response(400), response(200, '{"edits": [0]}')]
    with patch.object(httpx, "stream", side_effect=replies) as call:
        assert llm.chat_json("system", "fixture", schema=llm.IndexChoices.model_json_schema()) == {"edits": [0]}
        assert call.call_count == 2
        assert "response_format" in call.call_args_list[0].kwargs["json"]
        assert "response_format" not in call.call_args_list[1].kwargs["json"]


def _fake_tasks():
    def task(skill, activity_id, requires=(), priority=50, hours=2, mandatory=True):
        return {
            "skill": skill, "id": activity_id, "mandatory": mandatory, "state": "missing",
            "category": "Learning gap", "hours": hours, "gain": 10, "priority": priority,
            "priority_reasons": {"mandatory requirement": 100}, "requires": list(requires),
            "reason": f"Evidence reason for {skill}.", "action": f"Action for {skill}.",
        }
    return [
        task("Docker", "docker", priority=80),
        task("Kubernetes", "kubernetes", requires=["Docker"], priority=70, mandatory=False),
        task("SQL", "sql", priority=90),
    ]


def _fake_plan(tasks):
    selected = [task["skill"] for task in tasks]
    return {"tasks": tasks, "plans": [{"selected": selected, "strategies": ["Mandatory first"],
                                      "hours": sum(task["hours"] for task in tasks),
                                      "mandatory": [task["skill"] for task in tasks if task["mandatory"]],
                                      "projected": 70}],
            "budget": 14, "current": 60}


def test_learning_recommendations_rank_only_planner_shortlist_and_validate(client, monkeypatch):
    fields = parse_target(JAVA)
    analysis = client.post("/api/analyses", json={
        "title": "Synthetic backend role", "kind": "Placement notice", "raw": JAVA, "target": fields,
    }).json()
    aid = analysis["id"]
    fake = _fake_tasks()
    config = {"enabled": True, "provider": "llm", "model": "qwen2.5:1.5b",
              "base": "http://127.0.0.1:11434/v1", "key": ""}
    with patch.object(preparation, "prepare", return_value=_fake_plan(fake)), \
            patch.object(llm, "settings", return_value=config), \
            patch.object(llm, "chat_json", return_value={"order": [2, 0, 1]}) as model:
        result = client.post("/api/ai/learning", json={"analysis_id": aid, "revision": 0})
        assert result.status_code == 200
        body = result.json()
        assert body["provider"] == "llm" and body["revision"] == 0
        assert [item["skill"] for item in body["recommendations"]] == ["SQL", "Docker", "Kubernetes"]
        assert [item["activity_id"] for item in body["recommendations"]] == ["sql", "docker", "kubernetes"]
        assert body["recommendations"][0]["hours"] == 2
        assert body["recommendations"][0]["gain"] == 10
        assert body["recommendations"][0]["priority"] == 90
        assert model.call_count == 1
        # Prompt only contains planner activity descriptors, never profile text.
        assert "Synthetic Applicant" not in model.call_args.args[1]
        # A repeat at the same owner/revision reads the bounded cache.
        repeat = client.post("/api/ai/learning", json={"analysis_id": aid, "revision": 0}).json()
        assert repeat["provider"] == "llm" and model.call_count == 1

    with ai_routes._learning_cache_lock:
        ai_routes._learning_cache.clear()
    for bad in ({"order": [2, 0]}, {"order": [2, 1, 0]}, {"order": [0, 0, 2]},
                {"order": [2, 0, 99]}, {"order": [2, True, 0]}, {"order": [2, 0, 1], "claim": "x"},
                None, {"order": "SQL"}):
        with patch.object(preparation, "prepare", return_value=_fake_plan(fake)), \
                patch.object(llm, "settings", return_value=config), \
                patch.object(llm, "chat_json", return_value=bad):
            fallback = client.post("/api/ai/learning", json={"analysis_id": aid, "revision": 0}).json()
            assert fallback["provider"] == "rules"
            assert [item["skill"] for item in fallback["recommendations"]] == ["Docker", "Kubernetes", "SQL"]

    # Offline mode returns the deterministic planner shortlist without a provider call.
    with patch.object(preparation, "prepare", return_value=_fake_plan(fake)), \
            patch.object(llm, "settings", return_value={**config, "enabled": False}), \
            patch.object(llm, "chat_json") as model:
        offline = client.post("/api/ai/learning", json={"analysis_id": aid, "revision": 0}).json()
        assert offline["provider"] == "rules" and not model.called
        assert [item["skill"] for item in offline["recommendations"]] == ["Docker", "Kubernetes", "SQL"]

    # Unknown or stale revisions do not read a cached result.
    assert client.post("/api/ai/learning", json={"analysis_id": aid, "revision": 1}).status_code == 409
    # Invalid planner preferences surface as 422 without calling the provider.
    with patch.object(preparation, "prepare", side_effect=ValueError("Choose today or a future deadline.")), \
            patch.object(llm, "settings", return_value=config), \
            patch.object(llm, "chat_json") as model:
        invalid = client.post("/api/ai/learning", json={"analysis_id": aid, "revision": 0})
        assert invalid.status_code == 422 and "deadline" in invalid.json()["detail"]
        assert not model.called


def test_learning_cache_isolation_edit_invalidation_and_deletion(client):
    fields = parse_target(JAVA)
    analysis = client.post("/api/analyses", json={
        "title": "Synthetic cache role", "kind": "Placement notice", "raw": JAVA, "target": fields,
    }).json()
    aid = analysis["id"]
    fake = _fake_tasks()
    config = {"enabled": True, "provider": "llm", "model": "qwen2.5:1.5b",
              "base": "http://127.0.0.1:11434/v1", "key": ""}
    with patch.object(preparation, "prepare", return_value=_fake_plan(fake)), \
            patch.object(llm, "settings", return_value=config), \
            patch.object(llm, "chat_json", return_value={"order": [2, 0, 1]}) as model:
        assert client.post("/api/ai/learning", json={"analysis_id": aid, "revision": 0}).json()["provider"] == "llm"
        assert model.call_count == 1

        client.post("/api/logout")
        assert client.post("/api/auth/register", json={
            "email": "phase15a-second@example.invalid", "password": "Synthetic-Only-4831",
        }).is_success
        # Another owner cannot read the analysis or its cache entry.
        assert client.post("/api/ai/learning", json={"analysis_id": aid, "revision": 0}).status_code == 404
        assert model.call_count == 1

        client.post("/api/logout")
        assert client.post("/api/auth/login", json={
            "email": "audit@example.invalid", "password": "Synthetic-Only-4827",
        }).is_success
        edited = client.patch(f"/api/analyses/{aid}", json={
            "action": "requirements", "revision": 0,
            "target": {"required": ["Python", "SQL"], "preferred": ["Docker"], "responsibilities": [],
                       "eligibility": [], "deadlines": [], "review": []},
        })
        assert edited.status_code == 200 and edited.json()["revision"] == 1
        with patch.object(preparation, "prepare", return_value=_fake_plan(fake)):
            assert client.post("/api/ai/learning", json={"analysis_id": aid, "revision": 1}).json()["provider"] == "llm"
        assert model.call_count == 2

    # Deleting the owner removes the analysis and invalidates cached results.
    accounts = {key[0] for key in ai_routes._learning_cache}
    assert accounts
    assert client.request("DELETE", "/api/account", json={"password": "Synthetic-Only-4827"}).is_success
    assert not any(key[0] in accounts for key in ai_routes._learning_cache)
    assert client.post("/api/auth/register", json={
        "email": "phase15a-third@example.invalid", "password": "Synthetic-Only-4832",
    }).is_success
    with patch.object(llm, "settings", return_value=config), \
            patch.object(llm, "chat_json") as model:
        assert client.post("/api/ai/learning", json={"analysis_id": aid, "revision": 1}).status_code == 404
        assert not model.called


def test_learning_endpoint_requires_authentication(client):
    from fastapi.testclient import TestClient
    from backend import main
    client.post("/api/logout")
    with TestClient(main.app) as anonymous:
        assert anonymous.post("/api/ai/learning", json={
            "analysis_id": "missing", "revision": 0,
        }).status_code == 401


def test_learning_order_rejects_prerequisite_violation_unit():
    tasks = _fake_tasks()
    assert ai_routes._valid_learning_order(tasks, {"order": [1, 0, 2]}) is None
    assert [task["skill"] for task in ai_routes._valid_learning_order(tasks, {"order": [0, 2, 1]})] == [
        "Docker", "SQL", "Kubernetes"]
    assert ai_routes._valid_learning_order(tasks, {"order": [2, 0, True]}) is None


def test_requirement_hints_map_catalogue_and_keep_general_phrases_for_review(client):
    clauses = [
        "Required: Python and backend services for customer operations.",
        "Deploy services with Kubernetes or Docker.",
        "Docker is not required.",
        "Good communication is expected.",
    ]
    reply = {"suggestions": [
        {"clause": 0, "skill": "Python"},
        {"clause": 0, "skill": "backend services"},
        {"clause": 0, "skill": "customer operations"},
        {"clause": 1, "skill": "Kubernetes"},
        {"clause": 1, "skill": "Docker"},
        {"clause": 2, "skill": "Docker"},
        {"clause": 3, "skill": "communication"},
    ]}
    config = {"enabled": True, "provider": "llm", "model": "qwen2.5:1.5b",
              "base": "http://127.0.0.1:11434/v1", "key": ""}
    with patch.object(llm, "settings", return_value=config), \
            patch.object(llm, "chat_json", return_value=reply):
        response = client.post("/api/ai/requirements", json={"clauses": clauses})
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "hybrid"
    skills = {(item["skill"], item["canonical_id"], item["span"]) for item in body["suggestions"]}
    assert ("Python", "python", "Python") in skills
    assert ("Kubernetes", "kubernetes", "Kubernetes") in skills
    assert ("Docker", "docker", "Docker") in skills
    assert ("Communication", "communication", "communication") in skills
    # General phrases never become automatically addable technical skills.
    assert all(item["skill"] not in {"backend services", "customer operations"}
               for item in body["suggestions"])
    assert [item["span"] for item in body["uncertain"]] == [
        "backend services", "customer operations"]
    # Waived requirements are never promoted even when the model proposes them.
    assert all("Docker is not required." != item["clause"] for item in body["suggestions"])


def test_requirement_hints_only_general_phrases_returns_uncertain(client):
    clauses = ["We need backend services experience for customer operations."]
    config = {"enabled": True, "provider": "llm", "model": "qwen2.5:1.5b",
              "base": "http://127.0.0.1:11434/v1", "key": ""}
    with patch.object(llm, "settings", return_value=config), \
            patch.object(llm, "chat_json", return_value={"suggestions": [
                {"clause": 0, "skill": "backend services"}]}):
        body = client.post("/api/ai/requirements", json={"clauses": clauses}).json()
    assert body["suggestions"] == [] and body["mode"] == "hybrid"
    assert body["uncertain"][0]["span"] == "backend services"


def test_interview_feedback_links_missing_elements_to_reviewed_target(client):
    target = parse_target(JAVA)
    analysis = client.post("/api/analyses", json={
        "title": "Synthetic SQL target", "kind": "Placement notice", "raw": JAVA, "target": target,
    }).json()
    question = "Two requests try to reserve the last seat. How would you prevent a double booking?"
    answer = "I considered the last seat and the two requests."
    rules = {"enabled": False, "provider": "rules", "model": "qwen2.5:1.5b",
             "base": "http://127.0.0.1:11434/v1", "key": ""}
    with patch.object(llm, "settings", return_value=rules):
        response = client.post("/api/interview/feedback", json={
            "role": "software-engineer", "question": question, "answer": answer,
            "analysis_id": analysis["id"],
        })
    assert response.status_code == 200
    body = response.json()
    assert body["target"]["reviewed"] is True and "SQL" in body["target"]["skills"]
    assert any("SQL" in hint and "reviewed target requirements" in hint
               for hint in body["suggestions"])
    # Deterministic scoring signals are unchanged and no achievement is invented.
    assert "Action" not in body["signals"]
    assert all("I built" not in hint and "I achieved" not in hint
               for hint in body["suggestions"])
    # A generic question without a rubric still connects missing elements to the
    # reviewed target's top requirements for role relevance.
    with patch.object(llm, "settings", return_value=rules):
        generic = client.post("/api/interview/feedback", json={
            "role": "software-engineer", "question": "Describe a design decision you made.",
            "answer": "I considered the options and compared the two requests.",
            "analysis_id": analysis["id"],
        }).json()
    assert any("reviewed target requirements" in hint and "Java" in hint
               for hint in generic["suggestions"])


def test_interview_feedback_rejects_another_users_analysis(client):
    target = parse_target(JAVA)
    analysis = client.post("/api/analyses", json={
        "title": "Owned target", "kind": "Placement notice", "raw": JAVA, "target": target,
    }).json()
    client.post("/api/logout")
    assert client.post("/api/auth/register", json={
        "email": "phase15a-interview@example.invalid", "password": "Synthetic-Only-4833",
    }).is_success
    response = client.post("/api/interview/feedback", json={
        "role": "software-engineer", "question": "How would you prevent a double booking?",
        "answer": "I considered the requests and discussed the seat options.",
        "analysis_id": analysis["id"],
    })
    assert response.status_code == 404
