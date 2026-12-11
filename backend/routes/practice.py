"""Server-authoritative timed practice tests.

Questions and the answer key stay on the server. The client receives only the
question text and options, plus an absolute deadline. Scoring happens on
submit, so the timer cannot be bypassed by editing client state.
"""
import json
import random
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..catalog import questions, role as role_pack
from ..db import engine
from ..deps import query, student

router = APIRouter(prefix="/api/practice", tags=["practice"])
BANK = questions()
SECTIONS = ["aptitude", "core", "technical", "debugging", "coding"]
RNG = random.SystemRandom()


class StartRequest(BaseModel):
    role: str = "software-engineer"
    sections: list[str] = Field(default_factory=lambda: list(SECTIONS))
    per_section: int = Field(default=5, ge=1, le=20)
    duration_min: int = Field(default=20, ge=5, le=120)


class SubmitRequest(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict)


def public(question: dict) -> dict:
    data = {
        "id": question["id"],
        "section": question["section"],
        "topic": question["topic"],
        "difficulty": question["difficulty"],
        "question": question["question"],
        "options": question["options"],
    }
    if question.get("code"):
        data["code"] = question["code"]
    return data


def owned_attempt(db, attempt_id: str, owner: str):
    row = query(
        db,
        "SELECT * FROM attempts WHERE id=:id AND student=:owner",
        id=attempt_id,
        owner=owner,
    ).mappings().first()
    if not row:
        raise HTTPException(404, "Attempt unavailable.")
    return row


def served(db, owner: str) -> dict[str, int]:
    """Most recent serve time for each question this student has seen."""
    rows = query(
        db,
        "SELECT questions,started FROM attempts WHERE student=:owner ORDER BY started DESC LIMIT 60",
        owner=owner,
    ).mappings().all()
    seen: dict[str, int] = {}
    for row in rows:
        for qid in json.loads(row["questions"]):
            seen.setdefault(qid, row["started"])
    return seen


def pool_for(bank: list[dict], section: str, role: str) -> list[dict]:
    pool = [
        q for q in bank
        if q["section"] == section and ("all" in q["roles"] or role in q["roles"])
    ]
    return pool or [q for q in bank if q["section"] == section]


def history(db, owner: str, limit: int = 20) -> list[dict]:
    rows = query(
        db,
        "SELECT id,role,sections,score,total,status,started,submitted FROM attempts "
        "WHERE student=:owner ORDER BY started DESC LIMIT :limit",
        owner=owner,
        limit=limit,
    ).mappings().all()
    return [
        {
            **dict(row),
            "sections": json.loads(row["sections"]),
            "percent": round(100 * (row["score"] or 0) / row["total"], 1) if row["total"] else 0,
        }
        for row in rows
    ]


@router.get("/meta")
def meta(role: str = "software-engineer", u=Depends(student)):
    with engine.connect() as db:
        seen = served(db, u["id"])
        attempts = history(db, u["id"])
    counts = {}
    unseen = {}
    for section in SECTIONS:
        pool = pool_for(BANK, section, role)
        counts[section] = len(pool)
        unseen[section] = sum(1 for q in pool if q["id"] not in seen)
    return {"sections": SECTIONS, "counts": counts, "unseen": unseen, "attempts": attempts}


@router.post("/attempts")
def start(body: StartRequest, u=Depends(student)):
    if not role_pack(body.role):
        raise HTTPException(404, "Unknown role.")
    sections = [section for section in dict.fromkeys(body.sections) if section in SECTIONS]
    if not sections:
        raise HTTPException(422, "Choose at least one section.")
    with engine.connect() as db:
        seen = served(db, u["id"])
    chosen: list[dict] = []
    for section in sections:
        pool = pool_for(BANK, section, body.role)
        fresh = [q for q in pool if q["id"] not in seen]
        reused = sorted(
            (q for q in pool if q["id"] in seen),
            key=lambda q: seen.get(q["id"], 0),
        )
        RNG.shuffle(fresh)
        chosen.extend(fresh[: body.per_section])
        if len(fresh) < body.per_section:
            chosen.extend(reused[: body.per_section - len(fresh)])
    if not chosen:
        raise HTTPException(422, "No questions available for that selection.")
    # Guarantee a question never appears twice inside one attempt.
    unique: dict[str, dict] = {}
    for question in chosen:
        unique.setdefault(question["id"], question)
    chosen = list(unique.values())
    RNG.shuffle(chosen)
    now = int(time.time())
    attempt_id = str(uuid.uuid4())
    deadline = now + body.duration_min * 60
    with engine.begin() as db:
        query(
            db,
            "INSERT INTO attempts (id,student,role,sections,questions,answers,started,deadline,total,status) "
            "VALUES (:id,:student,:role,:sections,:questions,'{}',:started,:deadline,:total,'active')",
            id=attempt_id,
            student=u["id"],
            role=body.role,
            sections=json.dumps(sections),
            questions=json.dumps([q["id"] for q in chosen]),
            started=now,
            deadline=deadline,
            total=len(chosen),
        )
    return {
        "id": attempt_id,
        "role": body.role,
        "sections": sections,
        "questions": [public(q) for q in chosen],
        "total": len(chosen),
        "started": now,
        "deadline": deadline,
        "duration_min": body.duration_min,
        "server_time": now,
        "status": "active",
    }


@router.get("/attempts")
def list_attempts(u=Depends(student)):
    with engine.connect() as db:
        return history(db, u["id"])


@router.get("/attempts/{attempt_id}")
def get_attempt(attempt_id: str, u=Depends(student)):
    with engine.connect() as db:
        row = owned_attempt(db, attempt_id, u["id"])
    if row["status"] == "submitted" and row["result"]:
        return json.loads(row["result"])
    ids = json.loads(row["questions"])
    by_id = {q["id"]: q for q in BANK}
    now = int(time.time())
    return {
        "id": row["id"],
        "role": row["role"],
        "sections": json.loads(row["sections"]),
        "questions": [public(by_id[qid]) for qid in ids if qid in by_id],
        "total": row["total"],
        "started": row["started"],
        "deadline": row["deadline"],
        "server_time": now,
        "remaining": max(0, row["deadline"] - now),
        "status": row["status"],
    }


@router.post("/attempts/{attempt_id}/submit")
def submit(attempt_id: str, body: SubmitRequest, u=Depends(student)):
    with engine.begin() as db:
        row = owned_attempt(db, attempt_id, u["id"])
        if row["status"] == "submitted" and row["result"]:
            return json.loads(row["result"])
        ids = json.loads(row["questions"])
        by_id = {q["id"]: q for q in BANK}
        now = int(time.time())
        correct = wrong = unanswered = 0
        per_section: dict[str, dict] = {}
        per_topic: dict[str, dict] = {}
        review = []
        for qid in ids:
            question = by_id.get(qid)
            if not question:
                continue
            chosen = body.answers.get(qid)
            expected = question["answer"]
            section = per_section.setdefault(question["section"], {"correct": 0, "total": 0})
            topic = per_topic.setdefault(question["topic"], {"correct": 0, "total": 0})
            section["total"] += 1
            topic["total"] += 1
            if chosen is None:
                unanswered += 1
            elif chosen == expected:
                correct += 1
                section["correct"] += 1
                topic["correct"] += 1
            else:
                wrong += 1
            review.append(
                {
                    **public(question),
                    "chosen": chosen,
                    "correct": expected,
                    "is_correct": chosen == expected,
                    "explanation": question["explanation"],
                }
            )
        total = len(ids)
        score = correct
        percent = round(100 * score / total, 1) if total else 0
        result = {
            "id": attempt_id,
            "role": row["role"],
            "sections": json.loads(row["sections"]),
            "score": score,
            "total": total,
            "percent": percent,
            "correct": correct,
            "wrong": wrong,
            "unanswered": unanswered,
            "per_section": {
                name: {**stats, "percent": round(100 * stats["correct"] / stats["total"], 1)}
                for name, stats in per_section.items()
            },
            "per_topic": {
                name: {**stats, "percent": round(100 * stats["correct"] / stats["total"], 1)}
                for name, stats in per_topic.items()
            },
            "review": review,
            "late": now > row["deadline"],
            "started": row["started"],
            "submitted": now,
            "duration_used": now - row["started"],
            "status": "submitted",
        }
        query(
            db,
            "UPDATE attempts SET answers=:answers,submitted=:submitted,score=:score,result=:result,status='submitted' "
            "WHERE id=:id AND student=:owner",
            answers=json.dumps(body.answers),
            submitted=now,
            score=score,
            result=json.dumps(result),
            id=attempt_id,
            owner=u["id"],
        )
    return result
