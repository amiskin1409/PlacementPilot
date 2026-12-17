"""One endpoint that powers the student readiness dashboard."""
import json
import re
from datetime import date

from fastapi import APIRouter, Depends

from .. import evidence, match
from ..catalog import role as role_pack
from ..db import engine
from ..deps import query, student
from ..roadmap import progress as roadmap_progress
from .interview import schedule_time
from .jobs import JOBS, STATUSES, decorate, saved_ids, scheduled_events

router = APIRouter(prefix="/api", tags=["dashboard"])


def filled(lines) -> bool:
    return any(str(line).strip() for line in (lines or []))


def two_concrete_projects(lines):
    claims_by_title = {}
    for block in evidence.project_blocks(lines):
        claims = claims_by_title.setdefault(block["title"].casefold(), set())
        for line in block["lines"]:
            _, description = evidence.project_heading(line)
            claim = description or evidence.BULLET.sub("", line)
            if evidence.concrete(claim):
                claims.add(" ".join(re.findall(r"\w+", claim.casefold())))
    groups = [claims for claims in claims_by_title.values() if claims]
    return any(first - second and second - first for i, first in enumerate(groups) for second in groups[i + 1:])


def completeness(profile: dict) -> dict:
    sections = profile.get("sections", {}) or {}
    raw = profile.get("raw", "") or ""
    projects = sections.get("projects", []) or []
    checks = [
        {"label": "Master résumé saved", "pass": bool(raw.strip())},
        {"label": "Education section", "pass": filled(sections.get("education"))},
        {"label": "Skills section", "pass": filled(sections.get("skills"))},
        {"label": "Projects or experience", "pass": filled(projects) or filled(sections.get("experience"))},
        {"label": "Portfolio or code link", "pass": evidence.has_portfolio_url(match.reviewed_text(profile))},
        {"label": "Two concrete projects", "pass": two_concrete_projects(projects)},
    ]
    passed = sum(1 for check in checks if check["pass"])
    return {"percent": round(100 * passed / len(checks)), "checks": checks}


def band(score: float) -> str:
    if score >= 80:
        return "Interview ready"
    if score >= 60:
        return "Almost there"
    if score >= 35:
        return "Building momentum"
    return "Getting started"


@router.get("/dashboard")
def dashboard(u=Depends(student)):
    profile = json.loads(u["profile"])
    snapshot = match.profile_snapshot(profile)
    profile_check = completeness(profile)

    with engine.connect() as db:
        analyses_rows = query(
            db,
            "SELECT id,title,snapshot FROM analyses WHERE student=:owner",
            owner=u["id"],
        ).mappings().all()
        attempt_rows = query(
            db,
            "SELECT score,total,started FROM attempts WHERE student=:owner AND status='submitted' "
            "ORDER BY started ASC",
            owner=u["id"],
        ).mappings().all()
        roadmap_row = query(
            db,
            "SELECT plan,analysis FROM roadmaps WHERE student=:owner ORDER BY created DESC",
            owner=u["id"],
        ).mappings().first()
        app_rows = query(
            db,
            "SELECT status,COUNT(*) AS n FROM applications WHERE student=:owner GROUP BY status",
            owner=u["id"],
        ).mappings().all()
        app_events = query(
            db,
            "SELECT id,status,company,role,next_step,next_date,deadline,assessment_date,interview_date FROM applications "
            "WHERE student=:owner",
            owner=u["id"],
        ).mappings().all()
        interview_rows = query(
            db,
            "SELECT status,COUNT(*) AS n FROM interview_sessions WHERE student=:owner GROUP BY status",
            owner=u["id"],
        ).mappings().all()
        interview_upcoming_rows = query(
            db,
            "SELECT id,role,scheduled,interviewer FROM interview_sessions "
            "WHERE student=:owner AND status='planned' ORDER BY scheduled ASC",
            owner=u["id"],
        ).mappings().all()
        saved = saved_ids(db, u["id"])

    analyses = []
    for row in analyses_rows:
        try:
            snapshot_row = json.loads(row["snapshot"])
            insight = match.insights(snapshot_row)
        except Exception:
            continue
        analyses.append(
            {
                "id": row["id"],
                "title": row["title"],
                "role_fit": insight["role_fit"],
                "required_score": insight["required_score"],
                "preferred_score": insight["preferred_score"],
                "ats_score": insight["ats"]["target_estimate"],
                "keyword_score": insight["ats"]["keyword_score"],
                "technical_readiness": insight["readiness"],
                "gaps": [gap["skill"] for gap in insight["gaps"][:4]],
                "next_actions": insight["next_actions"][:3],
            }
        )
    analyses.sort(key=lambda item: item["role_fit"], reverse=True)

    recommendation = match.recommend_role(profile, u["id"]) if profile else None
    recommended_pack = role_pack(recommendation["id"]) if recommendation else None
    profile_fit = recommendation["fit"] if recommendation else 0

    best_attempt = max(
        (round(100 * (row["score"] or 0) / row["total"], 1) for row in attempt_rows if row["total"]),
        default=0,
    )
    recent_attempts = [
        {
            "percent": round(100 * (row["score"] or 0) / row["total"], 1),
            "started": row["started"],
        }
        for row in attempt_rows[-6:]
        if row["total"]
    ]
    counts = {status: 0 for status in STATUSES}
    for row in app_rows:
        counts[row["status"]] = counts.get(row["status"], 0) + row["n"]
    total_apps = sum(counts.values())
    today = date.today()
    upcoming_apps = scheduled_events(app_events, today)
    interview_counts = {"planned": 0, "completed": 0, "cancelled": 0}
    for row in interview_rows:
        interview_counts[row["status"]] = row["n"]
    interview_upcoming = []
    for row in interview_upcoming_rows:
        scheduled = (row["scheduled"] or "").strip()
        if not scheduled:
            continue
        try:
            local_time = schedule_time(scheduled)
            days = (local_time.date() - today).days
        except (ValueError, OverflowError, OSError):
            continue
        if days < 0:
            continue
        try:
            role_name = role_pack(row["role"])["name"]
        except (KeyError, TypeError):
            role_name = row["role"]
        interview_upcoming.append({
            "id": row["id"],
            "local_time": local_time.isoformat(),
            "role": row["role"],
            "role_name": role_name,
            "scheduled": scheduled,
            "interviewer": row["interviewer"] or "",
            "days": days,
        })

    interview_upcoming.sort(key=lambda event: (event["local_time"], event["id"]))

    plan = json.loads(roadmap_row["plan"]) if roadmap_row else None
    plan_progress = roadmap_progress(plan) if plan else {"done": 0, "total": 0, "percent": 0}
    match_score = analyses[0]["role_fit"] if analyses else profile_fit

    parts = [
        {"label": "Profile", "score": profile_check["percent"], "weight": 20},
        {"label": "Role match", "score": match_score, "weight": 30},
        {"label": "Mock tests", "score": best_attempt, "weight": 20},
        {"label": "Roadmap", "score": plan_progress["percent"], "weight": 15},
        {"label": "Applications", "score": min(100, total_apps * 25), "weight": 10},
        {"label": "Live interview", "score": min(100, interview_counts["completed"] * 50), "weight": 5},
    ]
    readiness = round(sum(part["score"] * part["weight"] for part in parts) / 100, 1)

    role_cache: dict = {}
    jobs = [decorate(job, profile, saved, role_cache=role_cache) for job in JOBS.values()]
    jobs.sort(key=lambda item: item["match"]["fit"], reverse=True)

    actions = []
    if profile_check["percent"] < 100:
        failing = [check["label"] for check in profile_check["checks"] if not check["pass"]]
        actions.append("Finish your profile: " + ", ".join(failing[:3]) + ".")
    if not analyses:
        target = recommended_pack["name"] if recommended_pack else "a target role"
        actions.append(f"Create a tailored analysis for {target}.")
    elif analyses[0]["gaps"]:
        actions.append("Close the biggest gaps: " + ", ".join(analyses[0]["gaps"][:3]) + ".")
    if not attempt_rows:
        actions.append("Take your first timed mock test.")
    if not plan:
        actions.append("Generate a study roadmap from your latest analysis.")
    if total_apps == 0:
        actions.append("Save and track your first matched job.")
    if interview_counts["completed"] == 0:
        actions.append("Book one live mock interview on incruit.online.")
    if not actions:
        actions.append("Keep practising: one timed test and one mock interview this week.")

    return {
        "readiness": {"score": readiness, "band": band(readiness), "parts": parts},
        "profile": profile_check,
        "recommended_role": recommendation,
        "analyses": analyses[:5],
        "practice": {"best": best_attempt, "attempts": len(attempt_rows), "recent": recent_attempts},
        "roadmap": {
            "analysis": roadmap_row["analysis"] if roadmap_row else None,
            "progress": plan_progress,
            "summary": plan.get("summary") if plan else None,
            "role_name": plan.get("role_name") if plan else None,
        },
        "applications": {
            "counts": counts,
            "total": total_apps,
            "upcoming": upcoming_apps[:5],
            "upcoming_7d": sum(1 for item in upcoming_apps if 0 <= item["days"] <= 7),
            "upcoming_30d": sum(1 for item in upcoming_apps if 0 <= item["days"] <= 30),
            "overdue": sum(1 for item in upcoming_apps if item["days"] < 0),
        },
        "interview": {**interview_counts, "upcoming": interview_upcoming[:5]},
        "jobs": jobs[:3],
        "next_actions": actions[:5],
    }
