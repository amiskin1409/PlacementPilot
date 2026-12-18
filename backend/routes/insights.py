"""Explainable insights for a saved analysis or the current profile."""
import json
from typing import Literal

from pydantic import BaseModel, Field

from fastapi import APIRouter, Depends, HTTPException

from .. import match, preparation
from ..catalog import canonical, role as role_pack
from ..db import engine
from ..deps import owned_analysis, query, student

router = APIRouter(prefix="/api", tags=["insights"])


@router.get("/analyses/{analysis_id}/insights")
def analysis_insights(analysis_id: str, role: str | None = None, u=Depends(student)):
    with engine.connect() as db:
        snapshot, _ = owned_analysis(db, analysis_id, u["id"])
        results = query(db, "SELECT result FROM attempts WHERE student=:owner AND status='submitted' "
                        "ORDER BY submitted, id", owner=u["id"]).scalars()
        counts = verified_answers(results)
    insight = match.insights(snapshot)
    topics = {canonical(option) for group in insight["required"] + insight["preferred"] for option in group.split(" or ")}
    insight["verified_answers"] = {topic: counts[topic] for topic in sorted(topics & counts.keys())}
    return insight


class Scenario(BaseModel):
    skills: dict[str, Literal["mention", "project"]] = Field(max_length=100)
    comparison_role: str | None = Field(default=None, max_length=100)


@router.post("/analyses/{analysis_id}/simulate")
def simulate(analysis_id: str, scenario: Scenario, u=Depends(student)):
    with engine.connect() as db:
        snapshot, revision = owned_analysis(db, analysis_id, u["id"])
        raw = query(db, "SELECT preferences FROM preparation_preferences WHERE analysis=:a AND student=:s AND revision=:r",
                    a=analysis_id, s=u["id"], r=revision).scalar()
    preferences = preparation.Preferences.model_validate_json(raw) if raw else preparation.Preferences()
    snapshot["_project_sources"] = match.project_sources(snapshot)
    cache = {}
    current = match.insights(snapshot, evidence_cache=cache)
    valid = set(current["required"] + current["preferred"])
    if scenario.skills.keys() - valid:
        raise HTTPException(422, "Choose skills from the reviewed analysis.")
    result = match.project_readiness(current, scenario.skills)
    tasks = preparation.classify(snapshot, current, preferences, {}, cache)
    selected = set()
    for name in scenario.skills:
        if tasks[name]["state"] != "demonstrated":
            preparation.include_prerequisites(tasks, name, selected)
    order = preparation.dependency_order(tasks, selected)
    result["hours"] = sum(preparation.exercise_schedule(tasks, order, preferences).values())
    if scenario.comparison_role:
        pack = role_pack(scenario.comparison_role)
        if not pack:
            raise HTTPException(422, "Unknown comparison role.")
        alternate = {**snapshot, "target": {"required": pack["required"], "preferred": pack["preferred"]}}
        result["comparison"] = match.project_readiness(match.insights(alternate), scenario.skills)
    return result


@router.get("/profile/insights")
def profile_insights(role: str = "software-engineer", u=Depends(student)):
    profile = json.loads(u["profile"])
    if not profile:
        raise HTTPException(422, "Save the master résumé first.")
    pack = role_pack(role)
    if not pack:
        raise HTTPException(404, "Unknown role.")
    snapshot = match.profile_snapshot(profile)
    snapshot["target"] = {"required": pack["required"], "preferred": pack["preferred"]}
    return match.insights(snapshot, pack)


@router.get("/profile/role-fit")
def role_fit(u=Depends(student)):
    """Rank every role pack for the saved profile."""
    profile = json.loads(u["profile"])
    if not profile:
        raise HTTPException(422, "Save the master résumé first.")
    ranking = match.saved_ranking(u["id"], profile)
    with engine.connect() as db:
        results = query(db, "SELECT result FROM attempts WHERE student=:owner AND status='submitted' "
                        "ORDER BY submitted, id", owner=u["id"]).scalars().all()
        coding = verified_answers(results, section="coding")
        verified = verified_answers(results)
    enriched = []
    for role in ranking["roles"]:
        pack = role_pack(role["id"])
        requirements = pack["required"] + pack["preferred"]
        topics = {canonical(option) for group in requirements for option in group.split(" or ")}
        enriched.append({**role, "coding_answers": coding if topics & {"Algorithms", "Problem Solving", "Data Structures"} else {},
                         "verified_answers": {topic: verified[topic] for topic in sorted(topics & verified.keys())}})
    return {**ranking, "roles": enriched, "best": enriched[0], "recommendations": enriched[:5]}


def verified_answers(results, section="technical"):
    """Count first-seen, correctly answered technical questions on completed, on-time attempts."""
    seen = set()
    counts = {}
    for raw in results:
        attempt = json.loads(raw or "{}")
        for row in attempt.get("review", []):
            if row["id"] in seen or row["section"] != section:
                continue
            seen.add(row["id"])
            if row["is_correct"] and not attempt.get("late"):
                topic = canonical(row["topic"])
                counts[topic] = counts.get(topic, 0) + 1
    return counts


class RoleCompareRequest(BaseModel):
    role_ids: list[str] = Field(min_length=1, max_length=3)


@router.post("/profile/compare-roles")
def compare_roles(body: RoleCompareRequest, u=Depends(student)):
    profile = json.loads(u["profile"] or "{}")
    if not profile:
        raise HTTPException(422, "Save the master résumé first.")
    unique_ids = list(dict.fromkeys(r.strip() for r in body.role_ids if r.strip()))[:3]
    if not unique_ids:
        raise HTTPException(422, "Select at least one role.")
    comparisons = []
    for rid in unique_ids:
        pack = role_pack(rid)
        if not pack:
            raise HTTPException(404, f"Unknown role: {rid}")
        fit_data = match.role_fit(profile, rid)
        snapshot = match.profile_snapshot(profile)
        snapshot["target"] = {"required": pack["required"], "preferred": pack["preferred"]}
        prep = preparation.prepare(snapshot, preparation.Preferences(), {})
        primary_hours = prep["plans"][0]["hours"] if prep.get("plans") else 0
        comparisons.append({
            "id": rid,
            "name": pack["name"],
            "readiness": fit_data.get("readiness", 0),
            "fit": fit_data.get("fit", 0),
            "demonstrated": fit_data.get("demonstrated", []),
            "verify": fit_data.get("verify", []),
            "missing": fit_data.get("missing", []),
            "prep_hours": primary_hours,
        })
    base_demo = set(comparisons[0]["demonstrated"]) if comparisons else set()
    for item in comparisons:
        item["transferable"] = sorted(base_demo & set(item["demonstrated"]))
    return {"roles": comparisons}


@router.get("/profile/recommend-role")
def recommend_role(u=Depends(student)):
    profile = json.loads(u["profile"])
    if not profile:
        raise HTTPException(422, "Save the master résumé first.")
    return {"recommendation": match.recommend_role(profile, u["id"])}

class PreparationRequest(preparation.Preferences):
    revision: int = Field(ge=0)


class TaskUpdate(BaseModel):
    revision: int = Field(ge=0)
    skill: str = Field(min_length=1, max_length=256)
    status: Literal["Not started", "In progress", "Completed (self-reported)", "Awaiting verification"]


@router.get("/analyses/{analysis_id}/preparation")
def preparation_settings(analysis_id: str, u=Depends(student)):
    with engine.connect() as db:
        _, revision = owned_analysis(db, analysis_id, u["id"])
        raw = query(db, "SELECT preferences FROM preparation_preferences WHERE analysis=:a AND student=:s AND revision=:r",
                    a=analysis_id, s=u["id"], r=revision).scalar()
        statuses = dict(query(db, "SELECT skill,status FROM preparation_tasks WHERE analysis=:a AND student=:s AND revision=:r",
                              a=analysis_id, s=u["id"], r=revision).all())
    return {"revision": revision, "preferences": json.loads(raw) if raw else None, "progress": statuses}


@router.post("/analyses/{analysis_id}/preparation")
def preparation_plan(analysis_id: str, body: PreparationRequest, u=Depends(student)):
    with engine.connect() as db:
        snapshot, revision = owned_analysis(db, analysis_id, u["id"])
        if body.revision != revision:
            raise HTTPException(409, "The reviewed target changed. Reopen the analysis.")
        attempts = query(db, "SELECT result FROM attempts WHERE student=:s AND status='submitted' ORDER BY submitted,id",
                         s=u["id"]).scalars().all()
    counts = verified_answers(attempts)
    for topic, count in verified_answers(attempts, section="coding").items():
        counts[topic] = counts.get(topic, 0) + count
    try:
        result = preparation.prepare(snapshot, body, counts)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    with engine.begin() as db:
        _, latest = owned_analysis(db, analysis_id, u["id"])
        if latest != revision:
            raise HTTPException(409, "The reviewed target changed. Reopen the analysis.")
        query(db, "INSERT INTO preparation_preferences (analysis,student,revision,preferences) VALUES (:a,:s,:r,:p) "
                  "ON CONFLICT(analysis,student,revision) DO UPDATE SET preferences=excluded.preferences",
              a=analysis_id,s=u["id"],r=revision,p=body.model_dump_json(exclude={"revision"}))
    return {**result, "revision": revision}


@router.patch("/analyses/{analysis_id}/preparation")
def update_preparation_task(analysis_id: str, body: TaskUpdate, u=Depends(student)):
    with engine.begin() as db:
        snapshot, revision = owned_analysis(db, analysis_id, u["id"])
        if body.revision != revision:
            raise HTTPException(409, "The reviewed target changed. Reopen the analysis.")
        if body.skill not in {r["skill"] for r in match.insights(snapshot)["gaps"]}:
            raise HTTPException(422, "Choose an actionable reviewed requirement.")
        query(db, "INSERT INTO preparation_tasks (analysis,student,revision,skill,status) VALUES (:a,:s,:r,:k,:v) "
                  "ON CONFLICT(analysis,student,revision,skill) DO UPDATE SET status=excluded.status",
              a=analysis_id,s=u["id"],r=revision,k=body.skill,v=body.status)
    return {"skill": body.skill, "status": body.status, "revision": revision}
