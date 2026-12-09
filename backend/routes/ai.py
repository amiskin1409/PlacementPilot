"""Optional AI assistance with a deterministic, offline-first fallback.

No student text leaves the machine unless the operator explicitly configures
an OpenAI-compatible endpoint (OPENAI_API_KEY / LLM_BASE_URL).
"""
from __future__ import annotations

import json
import os
import re

import httpx
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..catalog import role as role_pack
from ..evidence import ACTION

router = APIRouter(prefix="/api/ai", tags=["ai"])

WEAK = re.compile(r"^(worked on|helped( to)?|participated in|involved in|responsible for|was part of)\b", re.I)
METRIC = re.compile(r"(\d+(?:\.\d+)?\s?%|\b\d{2,}\b|₹|\$)", re.I)


class PolishRequest(BaseModel):
    lines: list[str] = Field(min_length=1, max_length=12)
    role: str = "software-engineer"


def provider() -> dict:
    key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
    base = os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    model = os.getenv("LLM_MODEL") or os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
    enabled = bool(key or os.getenv("LLM_BASE_URL"))
    return {"enabled": enabled, "provider": "llm" if enabled else "rules", "model": model, "base": base, "key": key}


def clean(line: str) -> dict:
    original = " ".join(line.split())
    text = original
    text = re.sub(r"^(i|we)\s+(was|were)\s+responsible for\s+", "", text, flags=re.I)
    text = re.sub(r"^my role was to\s+", "", text, flags=re.I)
    text = re.sub(r"^(i|we)\s+", "", text, flags=re.I)
    text = re.sub(r"^(worked on|helped( to)?|participated in|involved in)\s+", "", text, flags=re.I)
    if text and text[0].islower():
        text = text[0].upper() + text[1:]
    if text and not text.endswith((".", "!", "?")):
        text += "."
    notes = []
    if not ACTION.search(text[:40]):
        notes.append("Start with a strong action verb such as Built, Designed or Implemented.")
    if METRIC.search(original) is None:
        notes.append("Add one measurable result (users, %, requests, time saved).")
    if len(original.split()) > 32:
        notes.append("Trim this to one line; keep the action, technology and result.")
    if WEAK.search(original):
        notes.append("Replace the weak opening with what you actually built or changed.")
    return {
        "before": original,
        "after": text or original,
        "note": " ".join(notes) or "Good structure. Keep the evidence truthful.",
        "changed": text != original,
    }


def rule_suggestions(lines: list[str]) -> list[dict]:
    return [clean(line) for line in lines]


def llm_suggestions(lines: list[str], role: str) -> list[dict] | None:
    settings = provider()
    if not settings["enabled"]:
        return None
    pack = role_pack(role)
    role_name = pack["name"] if pack else role
    prompt = (
        f"You rewrite résumé bullets for a {role_name} application. "
        "Never invent facts, metrics, employers or technologies. "
        "Only tighten wording, start with an action verb and preserve meaning. "
        "Return JSON: {\"suggestions\":[{\"before\":\"...\",\"after\":\"...\",\"note\":\"...\"}]}. "
        "Keep the same order and one entry per input bullet.\n\nBullets:\n"
        + "\n".join(f"- {line}" for line in lines)
    )
    headers = {"Content-Type": "application/json"}
    if settings["key"]:
        headers["Authorization"] = f"Bearer {settings['key']}"
    try:
        response = httpx.post(
            settings["base"].rstrip("/") + "/chat/completions",
            headers=headers,
            json={
                "model": settings["model"],
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": "You are a careful résumé editor. Never fabricate experience."},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=15,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        content = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(content)
        suggestions = data.get("suggestions", [])
        if isinstance(suggestions, list) and suggestions:
            return suggestions
    except Exception:
        return None
    return None


@router.get("/status")
def status():
    settings = provider()
    return {"enabled": settings["enabled"], "provider": settings["provider"], "model": settings["model"]}


@router.post("/polish")
def polish(body: PolishRequest):
    suggestions = llm_suggestions(body.lines, body.role)
    if suggestions:
        return {"provider": "llm", "suggestions": suggestions}
    return {"provider": "rules", "suggestions": rule_suggestions(body.lines)}
