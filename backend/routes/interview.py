"""Mock-interview preparation and integration with the partner platform."""
from collections import OrderedDict
from hashlib import sha256
from datetime import datetime
from threading import Lock

import json
import os
import re
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from .. import llm, evidence, interview_prep, interview_rubrics
from ..metrics import measurements
from ..catalog import role as role_pack
from ..db import engine
from ..deps import owned_analysis, query, student

router = APIRouter(prefix="/api", tags=["interview"])
PLATFORM = os.getenv("INTERVIEW_PLATFORM_URL", "https://www.incruit.online/")

STATUSES = ["planned", "completed", "cancelled"]


def schedule_time(value: str) -> datetime:
    """Interpret date-only and naive times locally, and convert explicit offsets."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:[T ].+)?", value):
        raise ValueError("Use an ISO date or timestamp.")
    parsed = datetime.fromisoformat(value)
    try:
        return parsed.astimezone().replace(tzinfo=None) if parsed.tzinfo else parsed
    except (OverflowError, OSError) as exc:
        raise ValueError("Timestamp outside the local calendar range.") from exc


class SessionCreate(BaseModel):
    role: str = "software-engineer"
    scheduled: str | None = Field(default=None, max_length=40)
    interviewer: str = Field(default="", max_length=120)
    notes: str = Field(default="", max_length=2000)

    @field_validator("scheduled")
    @classmethod
    def validate_schedule(cls, value):
        if value:
            schedule_time(value)
        return value or None


class SessionUpdate(BaseModel):
    status: str | None = Field(default=None, pattern=r"^(planned|completed|cancelled)$")
    rating: int | None = Field(default=None, ge=1, le=5)
    notes: str | None = Field(default=None, max_length=2000)


def session_row(row) -> dict:
    return dict(row)


def sessions(db, owner: str) -> list[dict]:
    rows = query(
        db,
        "SELECT * FROM interview_sessions WHERE student=:owner ORDER BY created DESC",
        owner=owner,
    ).mappings().all()
    return [session_row(row) for row in rows]


def prep(profile: dict, role_id: str, pack: dict) -> dict:
    return {
        **interview_prep.prepare(profile, role_id),
        "platform": PLATFORM,
        "platform_note": "Book a live demo interview on the partner platform. PlacementPilot only links out; the session happens on incruit.online.",
    }


# Process-local, bounded cache. Do not retain raw profile text as a cache key.
_prep_cache = OrderedDict()
_cache_lock = Lock()
_key_locks = [Lock() for _ in range(16)]


def cached_prep(owner, raw, pack):
    config = llm.settings()
    fingerprint = sha256(raw.encode()).hexdigest()
    key = (owner, fingerprint, pack["id"], config["enabled"], config["base"], llm.task_model("interview",config))
    with _key_locks[hash(key) % len(_key_locks)]:
        with _cache_lock:
            item = _prep_cache.get(key)
            if item and item[0] > time.monotonic():
                _prep_cache.move_to_end(key)
                return item[1]
        value = prep(json.loads(raw), pack["id"], pack)
        if not config["enabled"] or value["ai"]["used"]:
            with _cache_lock:
                _prep_cache[key] = (time.monotonic()+180, value)
                _prep_cache.move_to_end(key)
                if len(_prep_cache) > 128:
                    _prep_cache.popitem(last=False)
        return value


@router.get("/interview")
def interview(role: str = "software-engineer", u=Depends(student)):
    pack = role_pack(role)
    if not pack:
        raise HTTPException(404, "Unknown role.")
    with engine.connect() as db:
        history = sessions(db, u["id"])
    return {**cached_prep(u["id"], u["profile"], pack), "sessions": history}


class DrillAnswer(BaseModel):
    role: str = Field(default="software-engineer", max_length=80)
    question: str = Field(default="", max_length=500)
    answer: str = Field(min_length=10, max_length=4000)
    analysis_id: str | None = Field(default=None, max_length=64)


def reviewed_target_skills(analysis_id: str | None, owner: str) -> list[str]:
    """Optional reviewed target requirements for coaching relevance only."""
    if not analysis_id:
        return []
    with engine.connect() as db:
        snapshot, _ = owned_analysis(db, analysis_id, owner)
    target = snapshot.get("target") or {}
    return list(dict.fromkeys(
        name for group in ("required", "preferred") for name in target.get(group, [])
        if isinstance(name, str) and name.strip()
    ))[:12]


@router.post("/interview/feedback")
def drill_feedback(body: DrillAnswer, u=Depends(student)):
    answer = body.answer.strip()
    if len(answer) < 10:
        raise HTTPException(422, "Describe your example in at least ten characters.")
    signals = [
        ("Context", bool(re.search(r"\b(?:when|while|during|goal|problem|task|needed)\b", answer, re.I)),
         "Describe the situation and what you needed to achieve."),
        ("Action", bool(evidence.ACTION.search(answer)), "Explain one action you personally took."),
        ("Outcome", bool(measurements(answer) or re.search(r"\b(?:result|enabled|resolved|prevented)\b", answer, re.I)),
         "Explain the observed outcome and how you checked it."),
    ]
    pack = role_pack(body.role)
    if not pack:
        raise HTTPException(422, "Unknown role.")
    target_skills = reviewed_target_skills(body.analysis_id, u["id"])
    rubric = interview_rubrics.feedback(body.question, answer, pack)
    if rubric:
        with engine.begin() as db:
            if rubric["review"]:
                query(db, "INSERT INTO interview_focus(student,role,skill) VALUES (:owner,:role,:skill) "
                      "ON CONFLICT(student,role,skill) DO NOTHING", owner=u["id"], role=pack["id"], skill=rubric["skill"])
            else:
                query(db, "DELETE FROM interview_focus WHERE student=:owner AND role=:role AND skill=:skill",
                      owner=u["id"], role=pack["id"], skill=rubric["skill"])
    hints = [hint for _, present, hint in signals if not present]
    if rubric:
        hints.extend(["Explain how you would verify " + concept + " in this scenario." for concept in rubric["review"]])
        hints.append(rubric["followup"])
    else:
        hints.append("Connect one specific decision in your answer to the question and explain how you checked it.")
    # Link missing answer elements to reviewed target requirements. This only adds
    # coaching pointers; deterministic signals and scoring above are unchanged.
    missing = [label for label, present, _ in signals if not present]
    relevant = []
    if target_skills:
        for skill in target_skills:
            if (rubric and skill == rubric["skill"]) or re.search(
                r"(?<!\w)" + re.escape(skill) + r"(?!\w)", body.question, re.I
            ):
                relevant.append(skill)
        if not relevant:
            # Generic interview questions still use the reviewed target for role relevance.
            relevant = target_skills[:3]
    if missing and relevant:
        hints.append(
            "Your answer is missing " + ", ".join(missing) + ". Connect it to reviewed "
            "target requirements such as " + ", ".join(relevant[:3]) + "."
        )
    hints = list(dict.fromkeys(hints))
    provider = "rules"
    if llm.settings()["enabled"] and len(hints) > 1:
        # Send coaching choices only. The student's answer and résumé stay local.
        result = llm.chat_json(
            "Select exactly one next coaching step from the supplied local hint descriptors. "
            "You may only choose one zero-based integer index from the list. "
            "Return JSON {\"edits\":[index]} and never write new advice, claims or facts.",
            json.dumps([{"index": index, "hint": hint} for index, hint in enumerate(hints)]),
            task="feedback", schema=llm.IndexChoices.model_json_schema())
        try:
            selected = llm.IndexChoices.model_validate(result).edits
        except ValueError:
            selected = []
        if len(selected) == 1 and 0 <= selected[0] < len(hints):
            hints.insert(0, hints.pop(selected[0]))
            provider = "llm"
    caution = ""
    if rubric and rubric["skill"] == "Machine Learning" and re.search(
        r"\baccuracy alone (?:is enough|is sufficient|always works)\b", answer, re.I
    ):
        caution = "Accuracy alone can hide rare-class errors. Inspect precision and recall on a representative split."
    return {"provider":provider, "rubric":rubric,
            "target": {"skills": target_skills, "reviewed": bool(target_skills)},
            "technical": caution or ("Compare your reasoning with these reference concepts. Term matches alone cannot establish correctness."
                          if rubric else "Technical correctness requires a question-specific reference or human review."),
            "relevance": ("Your answer mentions a reference concept." if rubric and rubric["mentioned"] else
                          "Explain explicitly how your answer addresses the question."),
            "explanation": ("Your answer connects a reason to an action." if re.search(r"\b(because|therefore|so that)\b",answer,re.I)
                            else "Explain why you chose that approach and identify a trade-off."),
            "signals":[label for label,present,_ in signals if present], "suggestions":hints}


@router.post("/interview/sessions")
def create_session(body: SessionCreate, u=Depends(student)):
    pack = role_pack(body.role)
    if not pack:
        raise HTTPException(404, "Unknown role.")
    session_id = str(uuid.uuid4())
    now = int(time.time())
    with engine.begin() as db:
        query(
            db,
            "INSERT INTO interview_sessions (id,student,role,scheduled,interviewer,status,rating,notes,created) "
            "VALUES (:id,:owner,:role,:scheduled,:interviewer,'planned',NULL,:notes,:created)",
            id=session_id,
            owner=u["id"],
            role=pack["id"],
            scheduled=body.scheduled,
            interviewer=body.interviewer,
            notes=body.notes,
            created=now,
        )
        row = query(
            db,
            "SELECT * FROM interview_sessions WHERE id=:id AND student=:owner",
            id=session_id,
            owner=u["id"],
        ).mappings().first()
    return session_row(row)


@router.patch("/interview/sessions/{session_id}")
def update_session(session_id: str, body: SessionUpdate, u=Depends(student)):
    with engine.begin() as db:
        row = query(
            db,
            "SELECT * FROM interview_sessions WHERE id=:id AND student=:owner",
            id=session_id,
            owner=u["id"],
        ).mappings().first()
        if not row:
            raise HTTPException(404, "Session unavailable.")
        query(
            db,
            "UPDATE interview_sessions SET status=:status,rating=:rating,notes=:notes WHERE id=:id AND student=:owner",
            status=body.status or row["status"],
            rating=body.rating if body.rating is not None else row["rating"],
            notes=body.notes if body.notes is not None else row["notes"],
            id=session_id,
            owner=u["id"],
        )
        updated = query(
            db,
            "SELECT * FROM interview_sessions WHERE id=:id AND student=:owner",
            id=session_id,
            owner=u["id"],
        ).mappings().first()
    return session_row(updated)
