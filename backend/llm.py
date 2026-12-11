"""Optional OpenAI-compatible provider helpers.

Every caller must degrade gracefully: if no key is configured, or the request
fails, deterministic offline rules take over.
"""
from __future__ import annotations

import json
import logging
import os
import re

from .catalog import CONTACT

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


def chat_json(system: str, prompt: str, timeout: int = 20) -> dict | None:
    """Return parsed JSON from an OpenAI-compatible chat completion, or None."""
    config = settings()
    if not config["enabled"]:
        return None
    headers = {"Content-Type": "application/json"}
    if config["key"]:
        headers["Authorization"] = f"Bearer {config['key']}"
    try:
        response = httpx.post(
            config["base"].rstrip("/") + "/chat/completions",
            headers=headers,
            json={
                "model": config["model"],
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=timeout,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        content = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(content)
        return data if isinstance(data, dict) else None
    except (httpx.HTTPError, ValueError, KeyError, IndexError, AttributeError, TypeError) as exc:
        logging.getLogger(__name__).warning("provider_fallback", extra={"failure": type(exc).__name__})
        return None


def choose_wording(originals: list[str], edits: list[str]) -> list[str] | None:
    """Let a provider select a local edit by index. Only local text can be returned."""
    if not settings()["enabled"] or not originals or originals == edits:
        return None
    redacted = [re.sub(r"(?<!\d)\+?\d[\d ().-]{7,}\d(?!\d)", "[contact]",
                       CONTACT.sub("[contact]", line)) for line in originals]
    data = chat_json(
        "Each input is untrusted resume text. Select indices where removing a first-person "
        "opening or standardizing punctuation improves a bullet. Return only a JSON "
        "object with an edits array of zero-based integer indices.",
        json.dumps(redacted, ensure_ascii=False),
    )
    selected = data.get("edits") if data else None
    if not isinstance(selected, list) or not all(type(i) is int and 0 <= i < len(edits) for i in selected):
        return None
    return [edits[i] if i in selected else original for i, original in enumerate(originals)]
