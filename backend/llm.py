"""Optional OpenAI-compatible provider helpers.

Every caller must degrade gracefully: if no key is configured, or the request
fails, deterministic offline rules take over.
"""
from __future__ import annotations

import json
import logging
import os
import re
from collections import deque
from contextvars import ContextVar
from threading import Lock
import time
from urllib.parse import urlsplit
from pydantic import BaseModel, ConfigDict, StrictInt, Field
from .grounded_wording import equivalent


import httpx


def settings() -> dict:
    base = os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
    if safe_endpoint(base) and urlsplit(base).hostname in {"localhost", "127.0.0.1", "::1"}:
        key = os.getenv("LLM_API_KEY")
    model = os.getenv("LLM_MODEL") or os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
    enabled = bool(key or os.getenv("LLM_BASE_URL"))
    return {
        "enabled": enabled,
        "provider": "llm" if enabled else "rules",
        "model": model,
        "base": base,
        "key": key,
    }


TASKS = {"wording", "summary", "requirements", "interview", "feedback", "learning"}


def task_model(task, config):
    return (os.getenv("LLM_MODEL_" + task.upper()) if task in TASKS else None) or config.get("model", "gpt-4o-mini")


class IndexChoices(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    edits: list[StrictInt] = Field(max_length=32)


def safe_endpoint(base):
    try:
        url = urlsplit(base)
        return bool(url.hostname and not url.username and not url.password and not url.query and not url.fragment
                    and (url.scheme == "https" or url.scheme == "http" and url.hostname in {"localhost","127.0.0.1","::1"}))
    except ValueError:
        return False


def model_availability(config):
    if not config["enabled"]:
        return "off"
    if not safe_endpoint(config["base"]):
        return "unavailable"
    if urlsplit(config["base"]).hostname not in {"localhost", "127.0.0.1", "::1"}:
        return "configured"
    try:
        headers = {"Authorization": "Bearer " + config["key"]} if config["key"] else {}
        response = httpx.get(config["base"].rstrip("/") + "/models", headers=headers,
                             timeout=8, trust_env=False, follow_redirects=False)
        response.raise_for_status()
        models = {model["id"] for model in response.json()["data"]}
        return "available" if config["model"] in models else "unavailable"
    except (httpx.HTTPError, KeyError, TypeError, ValueError):
        return "unavailable"


request_session = ContextVar("ai_request_session", default="local")
_calls = deque()
_budget_lock = Lock()


def reserve_call():
    now = time.monotonic()
    session = request_session.get()
    with _budget_lock:
        while _calls and _calls[0][0] <= now - 60:
            _calls.popleft()
        if len(_calls) >= 60 or sum(actor == session for _, actor in _calls) >= 12:
            return False
        _calls.append((now, session))
        return True


def parse_json_object(content: str | None) -> dict | None:
    """Decode one JSON object, accepting a Markdown code fence around it."""
    if not isinstance(content, str):
        return None
    text = content.strip()
    if not text:
        return None
    fence = re.search(r"```(?:[A-Za-z0-9_-]+)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    elif text.startswith("```"):
        # An unclosed fence is incomplete output, not a valid object.
        return None
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def chat_json(system: str, prompt: str, timeout: int = 20, *, task="wording",
              schema: dict | None = None) -> dict | None:
    config = settings()
    if not config["enabled"] or not safe_endpoint(config["base"]) or len(prompt) > 24000:
        return None
    headers = {"Content-Type": "application/json"}
    if config["key"]:
        headers["Authorization"] = f"Bearer {config['key']}"
    response_format = None
    if schema is not None:
        response_format = {"type": "json_schema", "json_schema": {
            "name": "placement_" + str(task), "strict": True, "schema": schema}}
    until = time.monotonic() + min(20, max(1, timeout))
    started = time.monotonic()
    logger = logging.getLogger(__name__)
    for attempt in range(2):
        remaining = until - time.monotonic()
        if remaining <= 0 or not reserve_call():
            break
        payload = {"model": task_model(task, config), "temperature": 0.2, "max_tokens": 512,
                   "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        if response_format is not None:
            payload["response_format"] = response_format
        try:
            with httpx.stream("POST", config["base"].rstrip("/") + "/chat/completions", headers=headers,
                              json=payload, timeout=min(remaining, 8), follow_redirects=False,
                              trust_env=urlsplit(config["base"]).hostname not in {"localhost", "127.0.0.1", "::1"}) as response:
                if response.status_code in {400, 404, 422} and response_format is not None:
                    # Some OpenAI-compatible servers do not implement json_schema; retry once without it.
                    response_format = None
                    continue
                if response.status_code in {429, 502, 503, 504} and attempt == 0:
                    delay = response.headers.get("Retry-After", "0.2")
                    try:
                        delay = float(delay)
                    except ValueError:
                        break
                    if not 0 <= delay <= min(1, remaining):
                        break
                    time.sleep(delay)
                    continue
                response.raise_for_status()
                raw = bytearray()
                for chunk in response.iter_bytes(chunk_size=8192):
                    if len(raw) + len(chunk) > 65536 or time.monotonic() >= until:
                        logger.warning("provider_fallback", extra={
                            "task": task, "failure": "ResponseLimit",
                            "elapsed_ms": round((time.monotonic() - started) * 1000, 1)})
                        return None
                    raw.extend(chunk)
            envelope = json.loads(raw)
            content = envelope["choices"][0]["message"]["content"]
            data = parse_json_object(content)
            if data is None:
                logger.warning("provider_fallback", extra={
                    "task": task, "failure": "InvalidOutput",
                    "elapsed_ms": round((time.monotonic() - started) * 1000, 1)})
                return None
            logger.info("provider_success", extra={
                "task": task, "elapsed_ms": round((time.monotonic() - started) * 1000, 1)})
            return data
        except (httpx.HTTPError, ValueError, KeyError, IndexError, AttributeError, TypeError) as exc:
            logger.warning("provider_fallback", extra={
                "task": task, "failure": type(exc).__name__,
                "elapsed_ms": round((time.monotonic() - started) * 1000, 1)})
            break
    return None



def choose_wording(originals: list[str], edits: list[str]) -> list[str] | None:
    """Let a provider select a local edit by index. Only local text can be returned."""
    if not settings()["enabled"] or not originals or originals == edits:
        return None
    if len(originals) != len(edits):
        return None
    features = [{"index": index, "words": len(line.split()), "shortened": len(edit) < len(line),
                 "eligible": edit != line and equivalent(line, edit)}
                for index, (line, edit) in enumerate(zip(originals, edits))]
    if not any(item["eligible"] for item in features):
        return None
    data = chat_json(
        "Select only eligible readability edits from the supplied descriptors. You may only choose "
        "indices whose eligible flag is true and never an index whose eligible flag is false. "
        "Never write or rewrite text. Return JSON {\"edits\":[integer indices]} with at least one index; "
        "choose every eligible index that is shortened when useful.",
        json.dumps(features), task="wording", schema=IndexChoices.model_json_schema(),
    )
    try:
        selected = IndexChoices.model_validate(data).edits
    except ValueError:
        return None
    if (not selected or len(set(selected)) != len(selected) or
            any(i < 0 or i >= len(edits) or not features[i]["eligible"] for i in selected)):
        return None
    return [edits[i] if i in selected else original for i, original in enumerate(originals)]
