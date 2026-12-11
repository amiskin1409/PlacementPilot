"""Optional AI wording assistance with a deterministic, offline-first fallback.

No student text leaves the machine unless the operator explicitly configures
an OpenAI-compatible endpoint (OPENAI_API_KEY / LLM_BASE_URL).
"""
from __future__ import annotations

import re

from fastapi import APIRouter
from pydantic import BaseModel, Field

from .. import llm
from ..catalog import role as role_pack
from ..evidence import ACTION

router = APIRouter(prefix="/api/ai", tags=["ai"])

WEAK = re.compile(r"^(worked on|helped( to)?|participated in|involved in|responsible for|was part of)\b", re.I)
METRIC = re.compile(r"(\d+(?:\.\d+)?\s?%|\b\d{2,}\b|₹|\$)", re.I)


class PolishRequest(BaseModel):
    lines: list[str] = Field(min_length=1, max_length=12)
    role: str = "software-engineer"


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
    data = llm.chat_json(
        "You are a careful résumé editor. Never fabricate experience.", prompt
    )
    suggestions = (data or {}).get("suggestions")
    if isinstance(suggestions, list) and suggestions:
        return suggestions
    return None


@router.get("/status")
def status():
    config = llm.settings()
    return {"enabled": config["enabled"], "provider": config["provider"], "model": config["model"]}


@router.post("/polish")
def polish(body: PolishRequest):
    suggestions = llm_suggestions(body.lines, body.role)
    if suggestions:
        return {"provider": "llm", "suggestions": suggestions}
    return {"provider": "rules", "suggestions": rule_suggestions(body.lines)}
