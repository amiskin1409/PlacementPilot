"""Evidence-grounded résumé review and an improved draft.

The deterministic pass always runs. An LLM, when configured, may tighten the
wording but is never allowed to invent employers, metrics or technologies —
measurement prompts remain separate from résumé content.
"""
from __future__ import annotations

import re
import time

from . import evidence, llm, tailor

from .grounded_wording import wording
from .metrics import measurements

MEASURES = (
    (r"\b(?:model|classifier|machine learning|prediction|training)\b",
     "If you evaluated the model, report the dataset size or a measured precision, recall, F1 or ROC-AUC score."),
    (r"\b(?:dashboard|visualization|chart|indicator)s?\b",
     "If recorded, describe the dataset size, supported indicators or measured rendering time."),
    (r"\b(?:database|schema|quer(?:y|ies)|index|postgresql)\b",
     "If measured, describe the schema size or query latency and how you checked it."),
    (r"\b(?:apis?|endpoints?|restful|throughput)\b",
     "If available, report the endpoint count, measured response time, throughput or test coverage."),
)


def _project_changes(lines):
    changes = []
    edits = {}
    for block in evidence.project_blocks(lines):
        prompted = set()
        for line in block["lines"]:
            body = evidence.BULLET.sub("", line).strip()
            if (line == block["title"] or evidence.stack_like(body) or
                    not (evidence.ACTION.search(body) or (evidence.BULLET.match(line) and len(body.split()) >= 5))):
                continue
            draft = wording(line)
            edits[line] = draft
            reason = ""
            has_measure = measurements(line) or re.search(
                r"\b\d+(?:\.\d+)?\s*(?:endpoints?|indicators?|tables?|rows?|samples?|ms|milliseconds?|%)\b"
                r"|\b(?:precision|recall|f1(?:-score)?|roc-auc)\s*(?:of|=|:)?\s*0?\.\d+", line, re.I)
            if not has_measure:
                for pattern, prompt in MEASURES:
                    if re.search(pattern, line, re.I) and prompt not in prompted:
                        reason = prompt
                        prompted.add(prompt)
                        break
            if reason or draft != line:
                changes.append(dict(where="Projects", current=line, suggested=reason or draft,
                                    reason="Optional measurement from this project." if reason else "Tighten the wording.",
                                    section="projects", draft=draft))
    return changes, edits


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
    decisions = snapshot.get("decisions", {}) or {}
    required = list(insight.get("required", []))
    rows = insight.get("rows", [])
    strengths = insight.get("strengths", [])
    gaps = insight.get("gaps", [])
    ats = insight.get("ats", {}) or {}
    # Deterministic, evidence-based ordering and normalisation. The proposal
    # never adds a fact; it reuses the reviewed lines.
    tailoring = tailor.propose(snapshot, insight)
    planned = tailoring["sections"]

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
             for line in planned.get(key, [])]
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
    changes = []
    for row in gaps:
        title, advice = row["coaching"]["title"], row["coaching"]["detail"]
        mandatory = row["skill"] in required
        minus.append(dict(title=title, detail=advice, severity="high" if mandatory else "low"))
        if mandatory:
            changes.append(dict(where="Projects or coursework", current=title, suggested=advice,
                                reason=f"{row['skill']} is required for this target.", section="projects", draft=""))
    project_changes, project_edits = _project_changes(planned.get("projects", []))
    changes.extend(project_changes)
    for check in ats.get("checks", []):
        if check["pass"] or not check.get("fix") or check["group"] == "keyword":
            continue
        minus.append(dict(title=check["label"], detail=check["detail"], severity="medium"))
        changes.append(dict(where=check["group"].title(), current=check["label"],
                            suggested=check["fix"], reason=check["detail"]))

    missing = [row["skill"] for row in rows if row["skill"] in required and row["primary_state"] == "missing"]
    summary = list(planned.get("summary", []))

    skills = [line for line in (planned.get("skills", []) or []) if str(line).strip()]
    projects = list(planned.get("projects", []) or [])
    approved = set(snapshot.get("approved", []))
    confirmed = [d["detail"] for skill,d in decisions.items() if "fact:"+skill in approved
                 and d.get("kind") == "confirmed" and d.get("detail")]

    rewritten = {
        "title": f"{role_name} — suggested résumé",
        "summary": summary,
        "header": list(planned.get("header", [])),
        "coursework": list(planned.get("coursework", [])),
        "skills": skills,
        "projects": [project_edits.get(line, line) for line in projects],
        "experience": [wording(line) for line in (planned.get("experience", []) or [])],
        "education": [line for line in (planned.get("education", []) or []) if str(line).strip()],
        "achievements": [line for line in (planned.get("achievements", []) or []) if str(line).strip()],
        "certifications": [line for line in (planned.get("certifications", []) or []) if str(line).strip()],
        "other": list(planned.get("other", [])),
        "confirmed evidence": confirmed,
        "to_learn": missing,
    }

    provider = "rules"
    notes = ["Suggested draft — verify every line before you use it."]
    if llm.settings()["enabled"]:
        enhanced = _llm_rewrite({"projects": projects, "experience": planned.get("experience", [])}, rewritten)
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
        "changes": _dedupe(changes, key="current"),
        "rewritten": rewritten,
        "tailoring": tailoring,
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
