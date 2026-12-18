"""Grounded local placement assistant using verified student workspace data."""
from __future__ import annotations

import json
from datetime import date

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from .. import llm, match, preparation
from ..db import engine
from ..deps import query, student

router = APIRouter(prefix="/api", tags=["assistant"])

SUGGESTED_QUESTIONS = [
    "What should I study today?",
    "Which role suits me best?",
    "Why is my readiness score low?",
    "What skills should I improve first?",
    "Which upcoming deadlines should I prioritize?",
    "What should I practice before my interview?",
]


class AssistantQuestion(BaseModel):
    question: str = Field(min_length=2, max_length=400)
    analysis_id: str | None = Field(default=None, max_length=64)


def _select_intent(q: str) -> str:
    text = q.casefold()
    if any(k in text for k in ("role", "suit", "career", "fit")):
        return "role"
    if any(k in text for k in ("deadline", "calendar", "upcoming", "schedule", "tracker", "interview date")):
        return "deadlines"
    if any(k in text for k in ("interview", "practice", "mock", "test", "quiz")):
        return "interview"
    if any(k in text for k in ("project", "highlight", "resume", "bullet")):
        return "projects"
    if any(k in text for k in ("why", "readiness", "low", "score")):
        return "readiness"
    if any(k in text for k in ("today", "study", "7 day", "seven day", "first", "improve", "learn", "next")):
        return "study"
    return "study"


@router.post("/assistant")
def ask_assistant(body: AssistantQuestion, u=Depends(student)):
    profile = json.loads(u["profile"] or "{}")
    if not profile:
        return {
            "answer": "Upload and save your master résumé in Prepare first so I can give advice grounded in your actual skills and projects.",
            "sources": ["workspace"],
            "links": [{"label": "Go to Prepare", "page": "Prepare"}],
            "provider": "rules",
        }

    intent = _select_intent(body.question)
    with engine.connect() as db:
        analyses = query(
            db, "SELECT id, title, snapshot FROM analyses WHERE student=:s ORDER BY id DESC LIMIT 5", s=u["id"]
        ).mappings().all()
        apps = query(
            db, "SELECT company, role, status, deadline, interview_date, assessment_date FROM applications WHERE student=:s", s=u["id"]
        ).mappings().all()

    active_analysis = None
    if body.analysis_id:
        active_analysis = next((a for a in analyses if a["id"] == body.analysis_id), None)
    if not active_analysis and analyses:
        active_analysis = analyses[0]

    rec = match.recommend_role(profile, u["id"])
    top_role = rec.get("name") or rec.get("id") or "Software Engineer"
    top_readiness = rec.get("readiness", 0)

    links = []
    sources = ["master_profile"]
    facts: list[str] = []

    if intent == "role":
        facts.append(f"Your highest evidence-backed role match is {top_role} ({top_readiness}% readiness).")
        if rec.get("missing"):
            facts.append(f"Missing required skills for {top_role}: {', '.join(rec['missing'][:5])}.")
        links = [{"label": "Compare careers", "page": "Analysis"}, {"label": "Matched jobs", "page": "Jobs"}]
        sources.append("role_fit")
    elif intent == "deadlines":
        today = date.today()
        upcoming = []
        for app in apps:
            for field, label in (("interview_date", "Interview"), ("assessment_date", "Assessment"), ("deadline", "Deadline")):
                val = app[field]
                if val:
                    try:
                        days = (date.fromisoformat(val) - today).days
                        if days >= 0:
                            upcoming.append((days, f"{app['company']} ({app['role']}) — {label} on {val} ({days}d)"))
                    except ValueError:
                        pass
        upcoming.sort(key=lambda x: x[0])
        if upcoming:
            facts.append("Prioritize these upcoming dates: " + "; ".join(text for _, text in upcoming[:4]) + ".")
        else:
            facts.append("You have no upcoming tracked deadlines or interview dates. Save or track an opportunity in Matched jobs or Tracker.")
        links = [{"label": "Open Tracker", "page": "Tracker"}, {"label": "Matched jobs", "page": "Jobs"}]
        sources.append("applications")
    elif intent == "interview":
        facts.append(f"Practice STAR answers and role fundamentals for {top_role} in Live interview and Practice library.")
        if active_analysis:
            snap = json.loads(active_analysis["snapshot"])
            ins = match.insights(snap)
            missing = [s["skill"] for s in ins.get("missing", [])[:4]]
            if missing:
                facts.append(f"Focus technical prep on missing target skills: {', '.join(missing)}.")
        links = [{"label": "Live interview", "page": "Interview"}, {"label": "Practice library", "page": "Practice"}]
        sources.append("interview_prep")
    elif intent == "projects":
        projs = (profile.get("details") or {}).get("projects", [])
        if projs:
            titles = [p.get("title") or "Untitled project" for p in projs[:3]]
            facts.append(f"Highlight your strongest detected projects: {', '.join(titles)}.")
            facts.append("Add measurable results (users, latency, or test counts) only where you actually observed them.")
        else:
            facts.append("No structured project blocks were detected yet. Add at least one project with tools used and your contribution in Prepare.")
        links = [{"label": "Edit résumé", "page": "Prepare"}, {"label": "Review & export", "page": "Analysis"}]
    elif intent == "readiness":
        facts.append(f"Your evidence-backed readiness for {top_role} is {top_readiness}%.")
        if rec.get("verify"):
            facts.append(f"Listed skills needing project/work verification: {', '.join(rec['verify'][:5])}.")
        if rec.get("missing"):
            facts.append(f"Missing required skills: {', '.join(rec['missing'][:5])}.")
        facts.append("Readiness only counts demonstrated or verified skills — listing a keyword alone does not grant full credit.")
        links = [{"label": "View Analysis", "page": "Analysis"}, {"label": "Open Roadmap", "page": "Roadmap"}]
        sources.append("evidence_readiness")
    else:  # study / 7-day / next
        if active_analysis:
            snap = json.loads(active_analysis["snapshot"])
            plan = preparation.prepare(snap, preparation.Preferences(), {})
            primary = plan["plans"][0] if plan.get("plans") else {}
            selected = primary.get("selected", [])[:4]
            if selected:
                facts.append(f"For {active_analysis['title']}, start with: {', '.join(selected)} ({primary.get('hours', 0)}h planned).")
            else:
                facts.append(f"Your target {active_analysis['title']} has no remaining mandatory skill gaps in the planner. Focus on timed mock tests and interview practice.")
            sources.append("preparation_plan")
        else:
            facts.append(f"Create a target analysis for {top_role} to generate a prioritized study plan.")
        links = [{"label": "Open Roadmap", "page": "Roadmap"}, {"label": "Practice library", "page": "Practice"}]

    deterministic_answer = " ".join(facts)
    provider = "rules"

    # Optional local Ollama phrasing refinement over grounded facts only
    if llm.settings()["enabled"] and facts:
        prompt = (
            "Rewrite the provided verified facts into a concise 2-3 sentence student guidance response. "
            "Do NOT add any new skills, numbers, dates, companies, or promises. "
            "Return only JSON {\"summary\": \"...\"}."
        )
        reply = llm.chat_json(prompt, json.dumps({"question": body.question, "facts": facts}), task="assistant")
        if isinstance(reply, dict) and isinstance(reply.get("summary"), str):
            candidate = reply["summary"].strip()
            # Accept only if reasonably bounded and contains no invented percentage/currency
            if 20 <= len(candidate) <= 600 and "%" not in candidate.replace(f"{top_readiness}%", ""):
                deterministic_answer = candidate
                provider = "llm"

    return {
        "answer": deterministic_answer,
        "intent": intent,
        "sources": sources,
        "links": links,
        "provider": provider,
    }
