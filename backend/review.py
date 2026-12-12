"""Evidence-grounded résumé review and an improved draft.

The deterministic pass always runs. An LLM, when configured, may tighten the
wording but is never allowed to invent employers, metrics or technologies —
missing facts stay as explicit placeholders.
"""
from __future__ import annotations

import re
import time

from . import evidence, llm
from .catalog import mentions

from .metrics import measurements
CLEAN_OPEN = re.compile(r"^I\s+(?=(?:built|created|designed|implemented|tested|deployed|developed|wrote)\b)", re.I)

PLACEHOLDER = "[your result — e.g. 30% faster, 500 users]"


def _tidy(line: str) -> tuple[str, list[str]]:
    original = " ".join(line.split())
    text = CLEAN_OPEN.sub("", original)
    if text and text[0].islower():
        text = text[0].upper() + text[1:]
    if text and not text.endswith((".", "!", "?")):
        text += "."
    reasons = []
    if not evidence.ACTION.search(original[:40]):
        reasons.append("start with an action verb")
    if not measurements(original):
        reasons.append("add one measurable result")
    if len(original.split()) > 32:
        reasons.append("keep it to one line")
    return (text or original), reasons


def _improved(line: str) -> tuple[str, str, str]:
    text, reasons = _tidy(line)
    draft = text
    if "start with an action verb" in reasons:
        text = "[Action verb] " + text[:1].lower() + text[1:]
    if "add one measurable result" in reasons:
        text = text.rstrip(".") + f" — {PLACEHOLDER}."
    if "keep it to one line" in reasons:
        text = text.rstrip(".") + " [trim to one line]."
    return text, "; ".join(reasons), draft


def _dedupe(items: list[dict], key: str = "title") -> list[dict]:
    seen = set()
    out = []
    for item in items:
        value = item.get(key, "")
        if value in seen:
            continue
        seen.add(value)
        out.append(item)
    return out


def build_review(snapshot: dict, insight: dict, role_name: str = "selected role") -> dict:
    sections = snapshot.get("sections", {}) or {}
    decisions = snapshot.get("decisions", {}) or {}
    required = list(insight.get("required", []))
    rows = insight.get("rows", [])
    strengths = insight.get("strengths", [])
    gaps = insight.get("gaps", [])
    ats = insight.get("ats", {}) or {}

    plus = []
    for row in strengths[:6]:
        plus.append(
            {
                "title": row["skill"],
                "detail": row.get("why") or "Evidence found.",
                "evidence": row.get("excerpt") or "",
            }
        )
    lines = [line for key in ("projects", "experience", "achievements", "certifications")
             for line in sections.get(key, [])]
    metric_lines = sum(1 for line in lines if measurements(line))
    if metric_lines:
        plus.append(
            {
                "title": "Measurable impact",
                "detail": f"{metric_lines} bullet(s) contain a number or measurable result.",
                "evidence": "",
            }
        )
    passed = [check["label"] for check in ats.get("checks", []) if check["pass"]]
    if passed:
        plus.append(
            {
                "title": "Résumé basics",
                "detail": "Passing checks: " + ", ".join(passed[:5]) + ".",
                "evidence": "",
            }
        )

    minus = []
    for row in gaps:
        severity = "high" if row["skill"] in required else "medium"
        present = row.get("present", True)
        minus.append(
            {
                "title": (
                    f"{row['skill']} is missing from your résumé"
                    if not present else f"{row['skill']} needs stronger evidence"
                ),
                "detail": (
                    f"No mention of {row['skill']} was found in the text we read. "
                    "Add it only if you have used it."
                    if not present else (row.get("why") or "No supporting activity found.")
                ),
                "severity": severity,
            }
        )
    for check in ats.get("checks", []):
        if check["pass"] or not check.get("fix"):
            continue
        minus.append(
            {
                "title": check["label"],
                "detail": check["detail"],
                "severity": "high" if check["group"] == "keyword" else "medium",
            }
        )

    changes = []
    for row in gaps[:6]:
        if row["skill"] not in required:
            continue
        present = row.get("present", True)
        changes.append(
            {
                "where": "Projects or coursework",
                "current": (
                    f"No mention of {row['skill']} in the résumé text."
                    if not present else f"{row['skill']} is listed but not shown in a project bullet."
                ),
                "suggested": (
                    f"Add a real project or coursework bullet that uses {row['skill']}: "
                    "what you built, the tools, and one result. Leave it out if you have not used it."
                    if not present else
                    f"Move {row['skill']} into a project or experience bullet and describe what you built with it."
                ),
                "reason": f"{row['skill']} is required for this target.",
                "section": "projects",
                "draft": "",
            }
        )
    for line in sections.get("projects", []) or []:
        improved, reason, draft = _improved(line)
        if improved != line:
            changes.append(
                {
                    "where": "Projects",
                    "current": line,
                    "suggested": improved,
                    "reason": reason or "Tighten the wording.",
                    "section": "projects",
                    "draft": draft,
                }
            )
    for check in ats.get("checks", []):
        if check["pass"] or not check.get("fix"):
            continue
        changes.append(
            {
                "where": check["group"].title(),
                "current": check["label"],
                "suggested": check["fix"],
                "reason": check["detail"],
            }
        )

    proven = [row["skill"] for row in rows if row["exact"] == 1]
    missing = [row["skill"] for row in rows if row["skill"] in required and not row["present"]]
    summary = list(sections.get("summary", []))

    skills = [line for line in (sections.get("skills", []) or []) if str(line).strip()]
    existing = " ".join(skills)
    for skill in required:
        if skill in proven and not mentions(skill, existing):
            skills.append(skill)

    projects = list(sections.get("projects", []) or [])
    for decision in decisions.values():
        if decision.get("kind") == "confirmed" and decision.get("detail"):
            projects.append(decision["detail"])

    rewritten = {
        "title": f"{role_name} — suggested résumé",
        "summary": summary,
        "header": list(sections.get("header", [])),
        "coursework": list(sections.get("coursework", [])),
        "skills": skills,
        "projects": [_tidy(line)[0] for line in projects],
        "experience": [_tidy(line)[0] for line in (sections.get("experience", []) or [])],
        "education": [line for line in (sections.get("education", []) or []) if str(line).strip()],
        "achievements": [line for line in (sections.get("achievements", []) or []) if str(line).strip()],
        "certifications": [line for line in (sections.get("certifications", []) or []) if str(line).strip()],
        "other": list(sections.get("other", [])),
        "to_learn": missing,
    }

    provider = "rules"
    notes = ["Suggested draft — verify every line before you use it."]
    if llm.settings()["enabled"]:
        enhanced = _llm_rewrite({"projects": projects, "experience": sections.get("experience", [])}, rewritten)
        if enhanced:
            for key, value in enhanced.items():
                if value:
                    rewritten[key] = value
            provider = "llm"
            notes.insert(0, "AI-assisted wording. Check the wording against your original experience.")

    return {
        "provider": provider,
        "role": role_name,
        "generated": int(time.time()),
        "plus": _dedupe(plus),
        "minus": _dedupe(minus),
        "changes": _dedupe(changes, key="suggested")[:12],
        "rewritten": rewritten,
        "notes": notes,
    }


def _llm_rewrite(original: dict, rewritten: dict) -> dict | None:
    out = {}
    for key in ("projects", "experience"):
        lines = original.get(key, [])
        edits = rewritten[key]
        result = llm.choose_wording(lines, edits)
        if result:
            out[key] = result
    return out or None
