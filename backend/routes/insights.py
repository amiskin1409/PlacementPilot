"""Explainable insights for a saved analysis or the current profile."""
import json
from typing import Literal

from pydantic import BaseModel, Field

from fastapi import APIRouter, Depends, HTTPException

from .. import match
from ..catalog import canonical, resources, role as role_pack
from ..roadmap import estimated_hours, fallback_resources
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


def scenario_result(snapshot, current, assumptions):
    applicable = {}
    for row in current["rows"]:
        if row["exact"] >= 1:
            continue
        skill = row["skill"]
        options = [assumptions[name] for name in {skill, *skill.split(" or ")} if name in assumptions]
        if options:
            applicable[skill] = "project" if "project" in options else "mention"
    projected = match.insights(snapshot, assumptions=applicable)
    score = projected["readiness"]
    return {
        "current": current["readiness"], "projected": score,
        "delta": round(score - current["readiness"], 1) if score is not None else None,
        "coverage": projected["role_fit"],
        "remaining": [r["skill"] for r in projected["gaps"]],
    }


@router.post("/analyses/{analysis_id}/simulate")
def simulate(analysis_id: str, scenario: Scenario, u=Depends(student)):
    with engine.connect() as db:
        snapshot, _ = owned_analysis(db, analysis_id, u["id"])
    current = match.insights(snapshot)
    valid = set(current["required"] + current["preferred"])
    if scenario.skills.keys() - valid:
        raise HTTPException(422, "Choose skills from the reviewed analysis.")
    result = scenario_result(snapshot, current, scenario.skills)
    remaining = {row["skill"] for row in current["gaps"]}
    result["hours"] = sum(estimated_hours(resources().get(s) or fallback_resources(s)) for s in scenario.skills
                          if s in remaining)
    if scenario.comparison_role:
        pack = role_pack(scenario.comparison_role)
        if not pack:
            raise HTTPException(422, "Unknown comparison role.")
        alternate = {**snapshot, "target": {"required": pack["required"], "preferred": pack["preferred"]}}
        result["comparison"] = scenario_result(alternate, match.insights(alternate), scenario.skills)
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


@router.get("/profile/recommend-role")
def recommend_role(u=Depends(student)):
    profile = json.loads(u["profile"])
    if not profile:
        raise HTTPException(422, "Save the master résumé first.")
    return {"recommendation": match.recommend_role(profile, u["id"])}
