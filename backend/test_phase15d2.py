"""Integration regressions using synthetic data and mocked providers."""
from unittest.mock import patch

import httpx
import pytest

from backend import job_sources, llm, opportunities


def test_local_availability_and_ambient_cloud_key(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("LLM_MODEL", "fixture")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    config = llm.settings()
    assert not config["key"]
    request = httpx.Request("GET", config["base"] + "/models")
    with patch.object(httpx, "get", side_effect=[
        httpx.Response(200, json={"data": [{"id": "other"}]}, request=request),
        httpx.Response(200, json={"data": [{"id": "fixture"}]}, request=request),
        httpx.ConnectError("offline"),
    ]) as get:
        assert llm.model_availability(config) == "unavailable"
        assert llm.model_availability(config) == "available"
        assert llm.model_availability(config) == "unavailable"
        assert get.call_args.kwargs["trust_env"] is False
        assert not get.call_args.kwargs["headers"]


@pytest.mark.parametrize(("provider", "field", "item"), [
    ("adzuna", "results", {"title": "Engineer", "redirect_url": "https://www.example.org/apply?id=21"}),
    ("jsearch", "data", {"job_title": "Engineer", "job_apply_link": "https://www.example.org/apply?id=21"}),
    ("jooble", "jobs", {"title": "Engineer", "link": "https://www.example.org/apply?id=21"}),
])
def test_aggregator_query_links(provider, field, item, monkeypatch):
    monkeypatch.setenv("JOBS_PROVIDER", provider)
    monkeypatch.setenv("JOBS_API_KEY", "synthetic")
    monkeypatch.setenv("JOBS_APP_ID", "synthetic")
    request = httpx.Request("GET", "https://example.invalid")
    response = httpx.Response(200, json={field: [item]}, request=request)
    method = "post" if provider == "jooble" else "get"
    with patch.object(httpx, method, return_value=response):
        [job] = job_sources.fetch("Engineer", "software-engineer")
    assert job["apply_url"] == "https://www.example.org/apply?id=21"


def test_board_requirements_and_application_identity():
    def vacancy(number):
        payload = {"id": number, "title": "Engineer", "location": {"name": "Remote in Europe"},
                   "absolute_url": f"https://www.example.org/apply?id={number}&utm_source=fixture",
                   "content": "<p>Required: Python</p><p>Preferred: SQL</p><p>Docker is not required.</p>",
                   "status": "withdrawn"}
        raw = job_sources._normalize("greenhouse", payload, "", board="fixture")
        return opportunities.normalise(raw, provider="greenhouse")

    jobs = [vacancy(10), vacancy(11)]
    assert opportunities.dedupe(jobs) == (jobs, [])
    for job in jobs:
        assert job["required_skills"] == ["Python"]
        assert job["preferred_skills"] == ["SQL"]
        assert job["remote_eligibility"]["india_eligible"] is None
        assert not opportunities.is_active(job)
