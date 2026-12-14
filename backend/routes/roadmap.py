"""Generate, persist and update a student's skill-gap roadmap."""
import json
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..preparation import Preferences
from .insights import verified_answers
from typing import Literal
from ..catalog import role as role_pack
from ..db import engine
from ..deps import owned_analysis, query, student
from ..roadmap import generate, progress

router = APIRouter(prefix="/api", tags=["roadmap"])


class PlanRequest(BaseModel):
    role: str = "software-engineer"
    hours_per_week: int = Field(default=8, ge=2, le=40)
    target_date: str | None = None
    preferences: Preferences | None = None
    analysis_revision: int | None = None
    strategy: Literal["Mandatory first","Maximum gain","Project focused","Balanced"] = "Mandatory first"


class StepUpdate(BaseModel):
    step_id: str
    status: str = Field(pattern=r"^(todo|doing|done|skipped)$")


    difficulty: Literal["normal","hard"] | None = None
    spent: float | None = Field(None, ge=0, le=10000, allow_inf_nan=False)
    revision: int | None = None


def present(row) -> dict:
    plan = json.loads(row.plan)
    return {
        "id": row.id,
        "analysis": row.analysis,
        "revision": row.revision,
        "created": row.created,
        **plan,
        "progress": progress(plan),
    }


def owned_roadmap(db, roadmap_id: str, owner: str):
    row = query(
        db,
        "SELECT * FROM roadmaps WHERE id=:id AND student=:owner",
        id=roadmap_id,
        owner=owner,
    ).mappings().first()
    if not row:
        raise HTTPException(404, "Roadmap unavailable.")
    return row


@router.post("/analyses/{analysis_id}/roadmap")
def create_plan(analysis_id: str, body: PlanRequest, u=Depends(student)):
    pack = role_pack(body.role)
    if not pack:
        raise HTTPException(404, "Unknown role.")
    with engine.begin() as db:
        snapshot, revision = owned_analysis(db, analysis_id, u["id"])
        if body.analysis_revision is not None and body.analysis_revision != revision:
            raise HTTPException(409, "Reopen the updated target.")
        prior = query(db,"SELECT plan FROM roadmaps WHERE analysis=:a AND student=:s ORDER BY created DESC,id DESC LIMIT 1",
                      a=analysis_id,s=u["id"]).scalar()
        attempts = query(db,"SELECT result FROM attempts WHERE student=:s AND status='submitted' ORDER BY submitted,id",
                         s=u["id"]).scalars().all()
        counts = verified_answers(attempts)
        for name, count in verified_answers(attempts, section="coding").items():
            counts[name] = counts.get(name,0) + count
        mistakes = {q["topic"] for data in attempts for q in json.loads(data or "{}").get("review",[])
                    if q["section"] in ("coding","technical") and q.get("chosen") is not None and not q["is_correct"]}
        try:
            prefs = body.preferences or Preferences(days=30,hours=body.hours_per_week,deadline=body.target_date)
            prefs = prefs.model_copy(update={"from_role":None,"to_role":None})
            plan = generate(snapshot, pack["id"], prefs, body.strategy, revision,
                            json.loads(prior) if prior else None, counts, mistakes, group_foundations=body.preferences is None)
        except ValueError as exc:
            raise HTTPException(422,str(exc)) from exc
        focus = query(db, "SELECT skill FROM interview_focus WHERE student=:owner AND role=:role ORDER BY skill",
                      owner=u["id"], role=pack["id"]).scalars().all()
        if focus:
            plan["advice"].append("Revisit reference concepts from your interview practice: " + ", ".join(focus) + ".")
        roadmap_id = f"{time.time_ns():016x}{uuid.uuid4().hex[:16]}"
        created = int(time.time())
        query(
            db,
            "INSERT INTO roadmaps (id,analysis,student,role,hours_per_week,target_date,plan,revision,created) "
            "VALUES (:id,:analysis,:student,:role,:hours,:target,:plan,0,:created)",
            id=roadmap_id,
            analysis=analysis_id,
            student=u["id"],
            role=pack["id"],
            hours=body.hours_per_week,
            target=plan["target_date"],
            plan=json.dumps(plan),
            created=created,
        )
        row = owned_roadmap(db, roadmap_id, u["id"])
    return present(row)


@router.get("/analyses/{analysis_id}/roadmap")
def latest_plan(analysis_id: str, u=Depends(student)):
    with engine.connect() as db:
        owned_analysis(db, analysis_id, u["id"])
        row = query(
            db,
            "SELECT * FROM roadmaps WHERE analysis=:analysis AND student=:owner ORDER BY created DESC,id DESC",
            analysis=analysis_id,
            owner=u["id"],
        ).mappings().first()
    if not row:
        raise HTTPException(404, "No roadmap yet.")
    return present(row)


@router.patch("/roadmaps/{roadmap_id}")
def update_step(roadmap_id: str, body: StepUpdate, u=Depends(student)):
    with engine.begin() as db:
        row = owned_roadmap(db, roadmap_id, u["id"])
        plan = json.loads(row.plan)
        step = next((item for item in plan.get("steps", []) if item["id"] == body.step_id), None)
        if not step:
            raise HTTPException(422, "Unknown roadmap step.")
        if body.revision is not None and row.revision != body.revision:
            raise HTTPException(409, "Reload the updated roadmap.")
        step["status"] = body.status
        if body.spent is not None:
            step["spent"] = body.spent
        if body.difficulty is not None:
            step["difficulty"] = body.difficulty
        plan["progress"] = progress(plan)
        updated = query(
            db,
            "UPDATE roadmaps SET plan=:plan,revision=revision+1 WHERE id=:id AND student=:owner AND revision=:old",
            old=row.revision,
            plan=json.dumps(plan),
            id=roadmap_id,
            owner=u["id"],
        )
        if updated.rowcount != 1:
            raise HTTPException(409, "Reload the updated roadmap.")
        row = owned_roadmap(db, roadmap_id, u["id"])
    return present(row)


@router.get("/roadmaps")
def list_plans(analysis: str | None = None, u=Depends(student)):
    with engine.connect() as db:
        if analysis:
            rows = query(
                db,
                "SELECT * FROM roadmaps WHERE student=:owner AND analysis=:analysis ORDER BY created DESC,id DESC",
                owner=u["id"],
                analysis=analysis,
            ).mappings().all()
        else:
            rows = query(
                db,
                "SELECT * FROM roadmaps WHERE student=:owner ORDER BY created DESC,id DESC",
                owner=u["id"],
            ).mappings().all()
    return [present(row) for row in rows]
