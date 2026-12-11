"""Optional OpenAI-compatible provider helpers.

Every caller must degrade gracefully: if no key is configured, or the request
fails, deterministic offline rules take over.
"""
from __future__ import annotations

import json
import os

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
    except Exception:
        return None
