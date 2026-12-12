"""Generate, persist and update a student's skill-gap roadmap."""
import json
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import match
from ..catalog import role as role_pack
from ..db import engine
from ..deps import owned_analysis, query, student
from ..roadmap import generate, progress

router = APIRouter(prefix="/api", tags=["roadmap"])


class PlanRequest(BaseModel):
    role: str = "software-engineer"
    hours_per_week: int = Field(default=8, ge=2, le=40)
    target_date: str | None = None


class StepUpdate(BaseModel):
    step_id: str
    status: str = Field(pattern=r"^(todo|doing|done)$")


def present(row) -> dict:
    plan = json.loads(row.plan)
    return {
        "id": row.id,
        "analysis": row.analysis,
        "revision": row.revision,
        "created": row.created,
        "progress": progress(plan),
        **plan,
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
        snapshot, _ = owned_analysis(db, analysis_id, u["id"])
        insight = match.insights(snapshot)
        plan = generate(insight, pack["id"], body.hours_per_week, body.target_date)
        focus = query(db, "SELECT skill FROM interview_focus WHERE student=:owner AND role=:role ORDER BY skill",
                      owner=u["id"], role=pack["id"]).scalars().all()
        if focus:
            plan["advice"].append("Revisit reference concepts from your interview practice: " + ", ".join(focus) + ".")
        roadmap_id = str(uuid.uuid4())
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
            target=body.target_date,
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
            "SELECT * FROM roadmaps WHERE analysis=:analysis AND student=:owner ORDER BY created DESC",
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
        step["status"] = body.status
        plan["progress"] = progress(plan)
        query(
            db,
            "UPDATE roadmaps SET plan=:plan,revision=revision+1 WHERE id=:id AND student=:owner",
            plan=json.dumps(plan),
            id=roadmap_id,
            owner=u["id"],
        )
        row = owned_roadmap(db, roadmap_id, u["id"])
    return present(row)


@router.get("/roadmaps")
def list_plans(analysis: str | None = None, u=Depends(student)):
    with engine.connect() as db:
        if analysis:
            rows = query(
                db,
                "SELECT * FROM roadmaps WHERE student=:owner AND analysis=:analysis ORDER BY created DESC",
                owner=u["id"],
                analysis=analysis,
            ).mappings().all()
        else:
            rows = query(
                db,
                "SELECT * FROM roadmaps WHERE student=:owner ORDER BY created DESC",
                owner=u["id"],
            ).mappings().all()
    return [present(row) for row in rows]
