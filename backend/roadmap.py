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


def _weeks_until(target_date: str | None) -> int | None:
    if not target_date:
        return None
    try:
        end = dt.date.fromisoformat(target_date)
    except ValueError:
        return None
    days = (end - dt.date.today()).days
    return max(1, math.ceil(days / 7)) if days >= 0 else 0


def _project_for(skill: str, pack: dict | None, target_gaps: set[str]) -> dict:
    if pack:
        candidates = [idea for idea in pack.get("projectIdeas", []) if skill in idea.get("skills", [])]
        if candidates:
            idea = max(candidates, key=lambda item: len(target_gaps.intersection(item["skills"])))
            return {"title": idea["title"], "brief": idea["brief"],
                    "target_skills": sorted(target_gaps.intersection(idea["skills"]))}
    return {
        "title": f"Mini project using {skill}",
        "brief": f"Build a small, working feature that uses {skill} and record one measurable result.",
    }


def generate(insight: dict, role_id: str, hours_per_week: int = 8, target_date: str | None = None) -> dict:
    hours_per_week = max(2, min(40, int(hours_per_week)))
    pack = role_pack(role_id)
    required = set(insight.get("required", []))
    gaps = list(insight.get("gaps", []))
    priority_order = {skill: index for index, skill in enumerate(insight.get("required", []) + insight.get("preferred", []))}
    gaps.sort(key=lambda gap: (0 if gap["skill"] in required else 1, priority_order.get(gap["skill"], 99)))

    steps, total = [], 0
    target_gaps = {gap["skill"] for gap in gaps}
    for index, gap in enumerate(gaps):
        skill = gap["skill"]
        items = resources().get(skill) or fallback_resources(skill)
        hours = min(20, max(3, sum(item.get("hours", 4) for item in items)))
        total += hours
        steps.append(
            {
                "id": f"step-{index + 1}",
                "skill": skill,
                "category": gap.get("category", "other"),
                "priority": "required" if skill in required else "preferred",
                "reason": (
                    "Required by the target role but not yet proven."
                    if skill in required
                    else "Preferred by the role and worth strengthening."
                ),
                "estimated_hours": hours,
                "week": max(1, math.ceil(total / hours_per_week)),
                "resources": items,
                "project": _project_for(skill, pack, target_gaps),
                "checkpoint": f"Ship the mini project, then add one truthful bullet proving {skill}.",
                "status": "todo",
            }
        )

    weeks = max([step["week"] for step in steps], default=0)
    available = _weeks_until(target_date)
    on_track = True if available is None else weeks <= available
    advice = []
    if steps and available is not None and not on_track:
        advice.append(
            f"This plan needs about {weeks} weeks but only {available} remain. "
            f"Increase study time to roughly {math.ceil(total / max(available, 1))} hours/week or cut preferred-skill steps."
        )
    if not steps:
        advice.append("No skill gaps found for this role. Move to timed tests and live interview practice.")
    if pack and pack.get("interviewTopics"):
        advice.append("Interview topics to revise: " + ", ".join(pack["interviewTopics"]) + ".")

    return {
        "role": role_id,
        "role_name": pack["name"] if pack else role_id,
        "hours_per_week": hours_per_week,
        "target_date": target_date,
        "total_hours": total,
        "weeks": weeks,
        "available_weeks": available,
        "on_track": on_track,
        "steps": steps,
        "summary": f"{len(steps)} steps · {total} hours · about {weeks} week(s) at {hours_per_week} h/week.",
        "advice": advice,
    }


def progress(plan: dict) -> dict:
    steps = plan.get("steps", [])
    done = sum(1 for step in steps if step.get("status") == "done")
    return {
        "done": done,
        "total": len(steps),
        "percent": round(100 * done / len(steps)) if steps else 0,
    }
