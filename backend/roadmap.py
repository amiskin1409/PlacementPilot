"""Turn skill gaps into a realistic, resource-backed study plan."""
from __future__ import annotations

import datetime as dt
import math
from urllib.parse import quote

from .catalog import resources, role as role_pack


def fallback_resources(skill: str) -> list[dict]:
    return [
        {
            "title": f"{skill} roadmap and basics",
            "platform": "roadmap.sh",
            "url": "https://roadmap.sh/",
            "type": "roadmap",
            "hours": 4,
        },
        {
            "title": f"{skill} practice questions",
            "platform": "GeeksforGeeks",
            "url": "https://www.geeksforgeeks.org/?s=" + quote(skill),
            "type": "article",
            "hours": 4,
        },
    ]


def estimated_hours(items):
    return min(20, max(3, sum(item.get("hours", 4) for item in items)))


def study_resources(skill, prerequisites):
    items = resources().get(skill, [])[:2]
    if not items:
        items = [{"title": "Use the practical assignment below", "platform": "PlacementPilot",
                  "url": "", "type": "local exercise", "hours": None}]
    return [{**r, "skills": [skill], "level": "focused practice", "prerequisites": prerequisites,
             "access": "Included offline" if not r["url"] else "Access unverified", "verified_on": None}
            for r in items]


def timetable(steps, today, daily_hours):
    from fractions import Fraction
    capacity = Fraction(str(daily_hours))
    elapsed = Fraction()
    timeline = []
    for step in steps:
        if step["status"] in ("done", "skipped") or not capacity:
            continue
        remaining = Fraction(str(step["estimated_hours"]))
        while remaining:
            day = int(elapsed // capacity)
            hours = min(remaining, capacity * (day + 1) - elapsed)
            timeline.append({"date": (today + dt.timedelta(days=day)).isoformat(),
                             "activity": step["id"], "skill": step["skill"], "hours": float(hours)})
            elapsed += hours
            remaining -= hours
    return timeline


def generate(snapshot, role_id, prefs, strategy, revision, previous=None, practice=None, mistakes=(), group_foundations=False):
    from . import preparation
    from .catalog import skill_identity
    result = preparation.prepare(snapshot, prefs, practice)
    bundle = next(b for b in result["plans"] if strategy in b["strategies"])
    previous = previous or {}
    old = {s["id"]: s for s in previous.get("steps", []) if previous.get("analysis_revision") == revision}
    steps = [s.copy() for s in old.values() if s["status"] in ("done", "skipped")]
    retained = {s["id"] for s in steps}
    rows = {r["skill"]: r for r in result["tasks"]}
    blocked = set()
    deferred = list(bundle["deferred"])
    for name, hours in bundle["schedule"].items():
        row = rows.get(name, {})
        option = row.get("option", name)
        identifier = "activity:" + skill_identity(name)["id"] + ":" + skill_identity(option)["id"]
        deps = row.get("requires", []) + row.get("foundations", [])
        if identifier in retained:
            if old[identifier]["status"] == "skipped":
                blocked.add(name)
            continue
        if blocked.intersection(deps):
            blocked.add(name)
            deferred.append(name)
            continue
        extension = row.get("extension", {})
        exercise = row.get("verification", f"Build and test a small example of {name}.")
        project = {"title": extension.get("project") or f"{option} practice exercise", "brief": exercise,
                   "delivery": extension.get("deliverable", "A runnable example and its test output."),
                   "target_skills": [option], "milestones": [exercise, "Reproduce the result and explain one edge case."],
                   "checkpoint": "Review the artifact against the exercise inputs and expected output."}
        prior = old.get(identifier, {})
        step = {"id": identifier, "skill": name, "option":option, "category": row.get("category","Foundation"),
                "priority":"preferred" if row and not row["mandatory"] else "required",
                "reason":row.get("action","Complete this foundation before its dependent exercise."),
                "state":row.get("state","Planning prerequisite"), "estimated_hours":hours, "week":1,
                "dependencies":deps, "resources":study_resources(option,deps), "project":project,
                "checkpoint":project["checkpoint"], "topics":row.get("practice_topics",[]),
                "verified_answers":row.get("practice_answers",{}), "status":prior.get("status","todo"),
                "difficulty":prior.get("difficulty","normal"), "spent":prior.get("spent",0)}
        steps.append(step)
    if group_foundations:
        # Older callers expect one progress item per target requirement.
        for foundation in [s for s in steps if s["state"] == "Planning prerequisite"]:
            parent = next((s for s in steps if foundation["skill"] in s["dependencies"]), None)
            if parent:
                parent["estimated_hours"] += foundation["estimated_hours"]
                parent["project"]["milestones"].insert(0, foundation["project"]["brief"])
                steps.remove(foundation)
    remaining = sum(s["estimated_hours"] for s in steps if s["status"] not in ("done","skipped"))
    for step in list(steps):
        revision_id = "review:" + step["id"]
        if (step["difficulty"] == "hard" or step.get("option") in mistakes) and remaining + 0.5 <= result["budget"] and (
                not step["id"].startswith("review:") and revision_id not in retained and step["status"] != "skipped"):
            steps.append({**step, "id":revision_id, "category":"Revision", "dependencies":[step["skill"]],
                          "reason":"Revisit a difficult or incorrectly answered topic and explain the correction.",
                          "estimated_hours":0.5, "spent":0, "status":"todo","difficulty":"normal"})
            remaining += 0.5
    today = dt.datetime.now(dt.timezone(dt.timedelta(minutes=prefs.utc_offset))).date()
    from fractions import Fraction
    daily = Fraction(str(prefs.hours)) / (7 if prefs.period == "week" else 1)
    timeline = timetable(steps,today,daily)
    return {"format":2,"analysis_revision":revision,"role":role_id,"role_name":snapshot.get("title") or role_id,
            "preferences":prefs.model_dump(mode="json"),"strategy":strategy,"start":today.isoformat(),
            "hours_per_week":float(daily*7),"target_date":prefs.deadline.isoformat() if prefs.deadline else None,
            "total_hours":remaining,"budget":result["budget"],"available_weeks":math.ceil(prefs.days/7),
            "weeks":math.ceil(((dt.date.fromisoformat(timeline[-1]["date"])-today).days+1)/7) if timeline else 0,
            "on_track":remaining<=result["budget"],"steps":steps,"timeline":timeline,"deferred":deferred,
            "actual":result["current"],"projected":bundle["projected"],"advice":[],
            "summary":f"{len(bundle['selected'])} target activities selected"}


def progress(plan: dict) -> dict:
    steps = plan.get("steps", [])
    done = sum(1 for step in steps if step.get("status") == "done")
    return {
        "done": done,
        "total": len(steps),
        "percent": round(100 * done / len(steps)) if steps else 0,
    }
