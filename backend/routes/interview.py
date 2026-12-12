"""Mock-interview preparation and integration with the partner platform."""
import json
import os
import re
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import evidence, interview_rubrics, match
from ..metrics import measurements
from ..catalog import role as role_pack
from ..db import engine
from ..deps import query, student

router = APIRouter(prefix="/api", tags=["interview"])
PLATFORM = os.getenv("INTERVIEW_PLATFORM_URL", "https://www.incruit.online/")

CHECKLIST = [
    "Re-read the job description and your tailored résumé side by side.",
    "Prepare a 90-second introduction: who you are, what you build, why this role.",
    "Pick two projects and rehearse problem → approach → result → trade-off.",
    "Solve three easy/medium DSA problems out loud, explaining complexity.",
    "Prepare two thoughtful questions for the interviewer.",
    "Use the STAR structure for behavioural answers.",
    "Test camera, microphone and internet 15 minutes early.",
]

BEHAVIOURAL = [
    "Tell me about yourself.",
    "Walk me through the project you are most proud of.",
    "Describe a technical disagreement in a team and how you handled it.",
    "Tell me about a time you had to learn something quickly.",
    "What is one weakness you are actively fixing?",
    "Why do you want this role and this company?",
]

STATUSES = ["planned", "completed", "cancelled"]


class SessionCreate(BaseModel):
    role: str = "software-engineer"
    scheduled: str | None = None
    interviewer: str = Field(default="", max_length=120)
    notes: str = Field(default="", max_length=2000)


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
    questions = list(BEHAVIOURAL)
    questions.extend(item[1] for item in interview_rubrics.for_role(pack))
    topics = pack.get("interviewTopics", [])
    for topic in topics[:5]:
        questions.append(f"Revise {topic} and be ready to explain the core concepts with one example.")
    gaps = []
    if profile:
        insight = match.role_fit(profile, role_id)
        for project in insight.get("project_evidence", [])[:2]:
            edge = project["evidence"][0]
            questions.append(f"Where did {edge['skill']} fit in {project['title']}, and how did you check the result?")
        gaps = [row["skill"] for row in insight.get("gaps", [])[:4]]
        for skill in gaps:
            questions.append(f"How would you get productive with {skill} in your first month?")
    return {
        "role": role_id,
        "role_name": pack["name"],
        "platform": PLATFORM,
        "platform_note": "Book a live demo interview on the partner platform. PlacementPilot only links out; the session happens on incruit.online.",
        "checklist": CHECKLIST,
        "prep_questions": questions,
        "topics": topics,
        "gaps": gaps,
    }


@router.get("/interview")
def interview(role: str = "software-engineer", u=Depends(student)):
    pack = role_pack(role)
    if not pack:
        raise HTTPException(404, "Unknown role.")
    profile = json.loads(u["profile"])
    with engine.connect() as db:
        history = sessions(db, u["id"])
    return {**prep(profile, pack["id"], pack), "sessions": history}


class DrillAnswer(BaseModel):
    role: str = Field(default="software-engineer", max_length=80)
    question: str = Field(default="", max_length=500)
    answer: str = Field(min_length=10, max_length=4000)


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
    rubric = interview_rubrics.feedback(body.question, answer, pack)
    if rubric:
        with engine.begin() as db:
            if rubric["review"]:
                query(db, "INSERT INTO interview_focus(student,role,skill) VALUES (:owner,:role,:skill) "
                      "ON CONFLICT(student,role,skill) DO NOTHING", owner=u["id"], role=pack["id"], skill=rubric["skill"])
            else:
                query(db, "DELETE FROM interview_focus WHERE student=:owner AND role=:role AND skill=:skill",
                      owner=u["id"], role=pack["id"], skill=rubric["skill"])
    return {"rubric": rubric, "signals": [label for label, present, _ in signals if present],
            "suggestions": [hint for _, present, hint in signals if not present]}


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
