"""Deterministic interview preparation with an optional, index-only AI re-order.

Every question is grounded in one of three local sources:

1. behavioural prompts with STAR guidance,
2. the selected role pack's interview topics and reference rubrics,
3. projects that actually appear in the student's reviewed r\u00e9sum\u00e9.

The optional provider can only re-order deterministic questions by index, so it
cannot invent a project, a metric or a technology.  When no key is configured,
or the request fails, the deterministic order is returned unchanged.
"""
from __future__ import annotations

import json

from . import interview_rubrics, match
from .llm import chat_json, settings

BEHAVIOURAL = [
    ("Tell me about yourself.", "90 seconds: who you are, what you build, why this role."),
    ("Walk me through the project you are most proud of.",
     "Problem \u2192 approach \u2192 result \u2192 trade-off, using only what you actually built."),
    ("Describe a technical disagreement in a team and how you handled it.",
     "Situation, the options considered, what you chose, and what you learned."),
    ("Tell me about a time you had to learn something quickly.",
     "Name the constraint, the source you used, and the observable outcome."),
    ("What is one weakness you are actively fixing?",
     "Pick a real gap and describe the concrete practice routine."),
    ("Why do you want this role and this company?",
     "Connect the role's actual requirements to your evidence; avoid generic praise."),
]

CHECKLIST = [
    "Re-read the job description and your tailored r\u00e9sum\u00e9 side by side.",
    "Prepare a 90-second introduction: who you are, what you build, why this role.",
    "Pick two projects and rehearse problem \u2192 approach \u2192 result \u2192 trade-off.",
    "Solve three easy/medium DSA problems out loud, explaining complexity.",
    "Prepare two thoughtful questions for the interviewer.",
    "Use the STAR structure for behavioural answers.",
    "Test camera, microphone and internet 15 minutes early.",
]


def _project_blocks(profile: dict, role_id: str) -> list[dict]:
    if not profile:
        return []
    insight = match.role_fit(profile, role_id)
    return insight.get("project_evidence", [])[:3]


def deterministic(profile: dict, pack: dict) -> dict:
    role_questions = [
        {
            "kind": "role",
            "skill": skill,
            "question": prompt,
            "reference": concepts,
            "followup": followup,
        }
        for skill, prompt, concepts, followup in interview_rubrics.for_role(pack)
    ]
    topic_questions = [
        {
            "kind": "role",
            "skill": topic,
            "question": f"Explain {topic} and where you have used it in your own work.",
            "reference": {},
            "followup": "What would you check first if it behaved unexpectedly?",
        }
        for topic in pack.get("interviewTopics", [])[:5]
    ]
    resume_questions = []
    for project in _project_blocks(profile, pack["id"]):
        title = project.get("title") or ""
        if not title or title.casefold().startswith("untitled"):
            title = "your project"
        edge = (project.get("evidence") or [None])[0]
        if edge and edge.get("skill"):
            skill = edge["skill"]
            if " or " in skill:
                question = (
                    f"In {title}, which of these did you personally use: {skill}? "
                    "Explain what you built and how you verified the result."
                )
            else:
                question = (
                    f"In {title}, what did you personally build with {skill}, "
                    "and how did you verify the result?"
                )
        else:
            question = (
                f"Walk me through the part of {title} you personally implemented, "
                "the trade-offs, and how you checked it."
            )
            skill = ""
        resume_questions.append({
            "kind": "resume",
            "skill": skill,
            "project": title,
            "question": question,
            "reference": {},
            "followup": "What evidence can you show for that claim?",
        })
    gaps = []
    if profile:
        insight = match.role_fit(profile, pack["id"])
        gaps = [row["skill"] for row in insight.get("gaps", [])[:4]]
        for skill in gaps:
            resume_questions.append({
                "kind": "gap",
                "skill": skill,
                "project": "",
                "question": f"You have not yet evidenced {skill}. What would your first week of learning look like?",
                "reference": {},
                "followup": "How would you demonstrate progress without overstating your r\u00e9sum\u00e9?",
            })
    behavioural = [
        {"kind": "behavioural", "skill": "", "question": question, "guidance": guidance,
         "reference": {}, "followup": ""}
        for question, guidance in BEHAVIOURAL
    ]
    return {
        "behavioural": behavioural,
        "role_specific": [*role_questions, *topic_questions],
        "resume_based": resume_questions,
        "all": [*behavioural, *role_questions, *topic_questions, *resume_questions],
        "gaps": gaps,
        "topics": pack.get("interviewTopics", []),
    }


def _ai_order(questions: list[dict]) -> list[dict] | None:
    """Ask a provider to rank existing questions by index only."""
    if not settings()["enabled"] or len(questions) < 3:
        return None
    prompts = [{"index": index, "kind": question["kind"],
                "skill": question.get("skill", "") if question["kind"] == "role" else ""}
               for index, question in enumerate(questions)]
    order_schema = {
        "type": "object",
        "properties": {"order": {"type": "array", "items": {"type": "integer"}, "maxItems": len(questions)}},
        "required": ["order"], "additionalProperties": False,
    }
    data = chat_json(
        "You are helping a placement candidate order practice questions. "
        "You may only return zero-based indices from the supplied list, most useful first. "
        "Never create new questions, projects or facts. Return JSON: {\"order\": [int, ...]}.",
        json.dumps(prompts, ensure_ascii=False), task="interview", schema=order_schema,
    )
    order = data.get("order") if isinstance(data,dict) and set(data) == {"order"} else None
    if (not isinstance(order, list) or len(order) > len(questions) or
            any(type(i) is not int or not 0 <= i < len(questions) for i in order) or len(set(order)) != len(order)):
        return None
    seen: set[int] = set()
    ranked = []
    for value in order:
        if type(value) is int and 0 <= value < len(questions) and value not in seen:
            seen.add(value)
            ranked.append(questions[value])
    if not ranked:
        return None
    ranked.extend(question for index, question in enumerate(questions) if index not in seen)
    return ranked


def prepare(profile: dict, role_id: str) -> dict:
    from .catalog import role as role_pack

    pack = role_pack(role_id)
    if not pack:
        return {}
    data = deterministic(profile, pack)
    ordered = _ai_order(data["all"])
    ai = {
        "enabled": settings()["enabled"],
        "used": ordered is not None,
        "note": "The optional provider can only re-order these local questions; "
                "it cannot add projects or claims.",
    }
    questions = ordered if ordered else data["all"]
    return {
        "role": pack["id"],
        "role_name": pack["name"],
        "checklist": CHECKLIST,
        "behavioural": data["behavioural"],
        "role_specific": data["role_specific"],
        "resume_based": data["resume_based"],
        "prep_questions": [question["question"] for question in questions],
        "questions": questions,
        "topics": data["topics"],
        "gaps": data["gaps"],
        "ai": ai,
    }
