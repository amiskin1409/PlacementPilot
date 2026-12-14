"""Server-authoritative timed practice tests and assessment analytics.

Questions and the answer key stay on the server. The client receives only the
question text and options, plus an absolute deadline. Scoring happens on
submit, so the timer cannot be bypassed by editing client state.

Phase 9 adds deterministic topic/difficulty filters, assessment kinds, an
analytics view and résumé-gap practice links.  There is no negative marking,
no percentile claim, and no code execution on the server.
"""
import json
import random
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import assessment, match
from ..catalog import questions, role as role_pack
from ..db import engine
from ..deps import query, student

router = APIRouter(prefix="/api/practice", tags=["practice"])
BANK = assessment.bank()
SECTIONS = ["aptitude", "core", "technical", "debugging", "coding"]
RNG = random.SystemRandom()


class StartRequest(BaseModel):
    role: str = "software-engineer"
    sections: list[str] = Field(default_factory=lambda: list(SECTIONS))
    per_section: int = Field(default=5, ge=1, le=20)
    topic: str | None = Field(None, max_length=256)
    topics: list[str] = Field(default_factory=list, max_length=20)
    difficulty: str | None = Field(None, pattern=r"^(easy|medium|hard)$")
    kind: str | None = Field(None, max_length=40)
    count: int | None = Field(None, ge=1, le=60)
    duration_min: int = Field(default=20, ge=5, le=120)


class SubmitRequest(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict)


def public(question: dict) -> dict:
    data = {
        "id": question["id"],
        "section": question["section"],
        "topic": question["topic"],
        "category": question.get("category"),
        "skill": question.get("skill"),
        "type": question.get("type", "mcq"),
        "difficulty": question["difficulty"],
        "estimated_time": question.get("estimated_time"),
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


def selected(body: StartRequest, owner: str, pack: dict) -> tuple[list[dict], list[str]]:
    """Resolve a validated question selection for a start request."""
    sections = [section for section in dict.fromkeys(body.sections) if section in SECTIONS]
    topics = [value for value in dict.fromkeys([*(body.topics or []), *( [body.topic] if body.topic else [])]) if value]
    kind = body.kind if body.kind in {row["id"] for row in assessment.KINDS} else None
    if kind:
        kind_row = next(row for row in assessment.KINDS if row["id"] == kind)
        sections = sections or list(kind_row["sections"])
    if not sections:
        raise HTTPException(422, "Choose at least one section.")
    with engine.connect() as db:
        seen = served(db, owner)
    chosen: list[dict] = []
    if kind:
        count = body.count or body.per_section * max(1, len(sections))
        chosen = assessment.pick(
            BANK, role=body.role, kind=kind, topics=topics, difficulty=body.difficulty,
            count=min(60, count), seen=seen, pack=pack,
        )
    elif topics or body.difficulty:
        chosen = assessment.pick(
            BANK, role=body.role, sections=sections, topics=topics,
            difficulty=body.difficulty, count=min(60, body.per_section * len(sections)),
            seen=seen, pack=pack,
        )
    else:
        for section in sections:
            pool = pool_for(BANK, section, body.role)
            fresh = [q for q in pool if q["id"] not in seen]
            reused = sorted((q for q in pool if q["id"] in seen), key=lambda q: seen.get(q["id"], 0))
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
    result = list(unique.values())
    RNG.shuffle(result)
    return result, sections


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
    return {
        "sections": SECTIONS,
        "counts": counts,
        "unseen": unseen,
        "attempts": attempts,
        "catalogue": assessment.catalogue(BANK),
    }


@router.post("/attempts")
def start(body: StartRequest, u=Depends(student)):
    pack = role_pack(body.role)
    if not pack:
        raise HTTPException(404, "Unknown role.")
    chosen, sections = selected(body, u["id"], pack)
    now = int(time.time())
    attempt_id = str(uuid.uuid4())
    deadline = now + body.duration_min * 60
    with engine.begin() as db:
        query(
            db,
            "INSERT INTO attempts (id,student,role,sections,questions,answers,started,deadline,total,status,kind,timed) "
            "VALUES (:id,:student,:role,:sections,:questions,'{}',:started,:deadline,:total,'active',:kind,:timed)",
            id=attempt_id,
            student=u["id"],
            role=body.role,
            sections=json.dumps(sections),
            questions=json.dumps([q["id"] for q in chosen]),
            started=now,
            deadline=deadline,
            total=len(chosen),
            kind=body.kind or "",
            timed=1 if body.duration_min else 0,
        )
    return {
        "id": attempt_id,
        "role": body.role,
        "kind": body.kind or "",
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
        "kind": row.get("kind") or "",
        "sections": json.loads(row["sections"]),
        "questions": [public(by_id[qid]) for qid in ids if qid in by_id],
        "total": row["total"],
        "started": row["started"],
        "deadline": row["deadline"],
        "server_time": now,
        "remaining": max(0, row["deadline"] - now),
        "saved_answers": json.loads(row["answers"]),
        "status": row["status"],
    }


def validate_answers(answers, ids):
    options = {q["id"]: len(q["options"]) for q in BANK if q["id"] in ids}
    if any(key not in options or not 0 <= index < options[key] for key, index in answers.items()):
        raise HTTPException(422, "Choose a valid option from this attempt.")
    return answers


@router.put("/attempts/{attempt_id}/answers")
def save_answers(attempt_id: str, body: SubmitRequest, u=Depends(student)):
    with engine.begin() as db:
        row = owned_attempt(db, attempt_id, u["id"])
        answers = validate_answers(body.answers, json.loads(row["questions"]))
        changed = query(db, "UPDATE attempts SET answers=:answers WHERE id=:id AND student=:owner "
                            "AND status='active' AND deadline>=:now",
                        answers=json.dumps(answers), id=attempt_id, owner=u["id"], now=int(time.time()))
        if not changed.rowcount:
            raise HTTPException(409, "The timed answer window has closed.")
    return {"saved": True}


@router.post("/attempts/{attempt_id}/submit")
def submit(attempt_id: str, body: SubmitRequest, u=Depends(student)):
    with engine.begin() as db:
        row = owned_attempt(db, attempt_id, u["id"])
        if row["status"] == "submitted" and row["result"]:
            return json.loads(row["result"])
        ids = json.loads(row["questions"])
        by_id = {q["id"]: q for q in BANK}
        now = int(time.time())
        answers = (json.loads(row["answers"]) if now > row["deadline"] else validate_answers(body.answers, ids))
        correct = wrong = unanswered = 0
        per_section: dict[str, dict] = {}
        per_topic: dict[str, dict] = {}
        review = []
        for qid in ids:
            question = by_id.get(qid)
            if not question:
                continue
            chosen = answers.get(qid)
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
            "kind": row.get("kind") or "",
            "sections": json.loads(row["sections"]),
            "score": score,
            "total": total,
            "percent": percent,
            "correct": correct,
            "wrong": wrong,
            "unanswered": unanswered,
            "negative_marking": False,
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
            "note": "Practice score only. Not a hiring prediction, percentile or r\u00e9sum\u00e9 evidence.",
        }
        changed = query(
            db,
            "UPDATE attempts SET answers=:answers,submitted=:submitted,score=:score,result=:result,status='submitted' "
            "WHERE id=:id AND student=:owner AND status='active'",
            answers=json.dumps(answers),
            submitted=now,
            score=score,
            result=json.dumps(result),
            id=attempt_id,
            owner=u["id"],
        )
        if not changed.rowcount:
            return json.loads(owned_attempt(db, attempt_id, u["id"])["result"])
    return result


def result_rows(db, owner: str):
    rows = query(
        db,
        "SELECT id,role,sections,score,total,status,started,submitted,result FROM attempts "
        "WHERE student=:owner ORDER BY started DESC LIMIT 60",
        owner=owner,
    ).mappings().all()
    return [dict(row) for row in rows]


@router.get("/analytics")
def analytics(role: str = "software-engineer", u=Depends(student)):
    """Aggregate practice performance.  Never a percentile or hiring claim."""
    with engine.connect() as db:
        rows = result_rows(db, u["id"])
    data = assessment.analytics(rows, BANK)
    profile = json.loads(u["profile"])
    catalog = assessment.catalogue(BANK)
    data["role"] = role
    data["diagnostics"] = {
        "visible_questions": catalog["total"],
        "sections": catalog["sections"],
        "difficulties": catalog["difficulties"],
        "kinds": catalog["kinds"],
    }
    if profile:
        snapshot = match.profile_snapshot(profile)
        data["gaps"] = assessment.gap_recommendations(snapshot, role, BANK)
    else:
        data["gaps"] = []
    return data


@router.get("/gaps")
def gaps(role: str = "software-engineer", u=Depends(student)):
    profile = json.loads(u["profile"])
    if not profile:
        return {
            "gaps": [],
            "note": "Save your reviewed master r\u00e9sum\u00e9 to link practice topics to documented skill gaps.",
        }
    snapshot = match.profile_snapshot(profile)
    return {
        "role": role,
        "gaps": assessment.gap_recommendations(snapshot, role, BANK),
        "note": "Practice completion does not add evidence to your r\u00e9sum\u00e9. "
                "Only your own, verifiable work does.",
    }
