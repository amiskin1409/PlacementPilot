"""Optional OpenAI-compatible provider helpers.

Every caller must degrade gracefully: if no key is configured, or the request
fails, deterministic offline rules take over.
"""
from __future__ import annotations

import json
import logging
import os
from collections import deque
from contextvars import ContextVar
from threading import Lock
import time
from urllib.parse import urlsplit
from pydantic import BaseModel, ConfigDict, StrictInt, Field
from .grounded_wording import equivalent


import httpx


def settings() -> dict:
    key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
    base = os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    model = os.getenv("LLM_MODEL") or os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
    enabled = bool(key or os.getenv("LLM_BASE_URL"))
    return {
        "enabled": enabled,
        "provider": "llm" if enabled else "rules",
        "model": model,
        "base": base,
        "key": key,
    }


TASKS = {"wording", "summary", "requirements", "interview", "feedback"}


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


def chat_json(system: str, prompt: str, timeout: int = 20, *, task="wording") -> dict | None:
    config = settings()
    if not config["enabled"] or not safe_endpoint(config["base"]) or len(prompt) > 24000:
        return None
    headers = {"Content-Type": "application/json"}
    if config["key"]:
        headers["Authorization"] = f"Bearer {config['key']}"
    payload = {"model":task_model(task, config), "temperature":0.2, "max_tokens":512,
               "messages":[{"role":"system","content":system},{"role":"user","content":prompt}]}
    until = time.monotonic() + min(20, max(1, timeout))
    for attempt in range(2):
        remaining = until - time.monotonic()
        if remaining <= 0 or not reserve_call():
            break
        try:
            with httpx.stream("POST", config["base"].rstrip("/") + "/chat/completions", headers=headers,
                              json=payload, timeout=min(remaining, 8), follow_redirects=False) as response:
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
                    if len(raw)+len(chunk) > 65536 or time.monotonic() >= until:
                        return None
                    raw.extend(chunk)
            content = json.loads(raw)["choices"][0]["message"]["content"]
            data = json.loads(content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
            return data if isinstance(data, dict) else None
        except (httpx.HTTPError, ValueError, KeyError, IndexError, AttributeError, TypeError) as exc:
            logging.getLogger(__name__).warning("provider_fallback", extra={"failure": type(exc).__name__})
            break
    return None


def choose_wording(originals: list[str], edits: list[str]) -> list[str] | None:
    """Let a provider select a local edit by index. Only local text can be returned."""
    if not settings()["enabled"] or not originals or originals == edits:
        return None
    if len(originals) != len(edits):
        return None
    features = [{"words":len(line.split()), "shortened": len(edit) < len(line),
                 "eligible": edit != line and equivalent(line,edit)} for line,edit in zip(originals,edits)]
    data = chat_json(
        "Select eligible readability edits using only these local edit descriptors. "
        "Return JSON with edits, an array of zero-based integer indices.",
        json.dumps(features), task="wording",
    )
    try:
        selected = IndexChoices.model_validate(data).edits
    except ValueError:
        return None
    if len(set(selected)) != len(selected) or any(i < 0 or i >= len(edits) for i in selected):
        return None
    return [edits[i] if i in selected and equivalent(original, edits[i]) else original for i, original in enumerate(originals)]
