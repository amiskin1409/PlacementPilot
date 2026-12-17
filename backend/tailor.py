"""Deterministic résumé tailoring for one reviewed target.

This is the conservative foundation for Phase 7. It never invents content:

* existing projects are only reordered by evidence already in the résumé,
* existing skill entries are normalised, de-duplicated and ordered,
* exact duplicate lines are removed,
* unrecognised requirements are reported but never inserted.

The proposals it emits use the same keys and approval workflow as
:func:`backend.evidence.proposals`, so an approved change is applied to the
target's tailored PDF without touching the master profile.
"""
from __future__ import annotations

import re

from . import evidence
from .catalog import SKILLS, canonical, mentions

SKILL_LABEL = re.compile(r"^\s*([A-Za-z][A-Za-z &/+.-]{1,30})\s*:\s*(.+)$")
SKILL_SPLIT = re.compile(r"\s*[,;|]\s*")
BULLET_LEAD = re.compile(r"^\s*(?:[-\u2022*\u00b7\u2013\u2014]|\(?\d+[.)])\s*")
DEDUPE_SECTIONS = (
    "summary", "coursework", "experience", "education",
    "achievements", "certifications", "other",
)
TITLE_FALLBACK = "Untitled project"


def _alternatives(skill: str) -> list[str]:
    return [part.strip() for part in re.split(r"\s+or\s+", skill, flags=re.I) if part.strip()]


def _row_lookup(rows) -> dict[str, dict]:
    lookup: dict[str, dict] = {}
    for row in rows:
        for option in _alternatives(row["skill"]) or [row["skill"]]:
            lookup.setdefault(canonical(option).casefold(), row)
    return lookup


def _rank(row: dict | None, required: set[str], preferred: set[str]) -> int:
    if not row:
        return 0
    skill = row["skill"]
    level = int(row.get("level") or 0)
    if skill in required:
        return 40 + level
    if skill in preferred:
        return 20 + level
    return level


def _normalise_item(item: str) -> tuple[str, str | None]:
    """Return the catalogue spelling of one skill item and the original if changed."""
    text = BULLET_LEAD.sub("", str(item)).strip(" .;:")
    text = " ".join(text.split())
    if not text:
        return "", None
    fixed = canonical(text)
    if fixed != text and fixed in SKILLS:
        return fixed, text
    return text, None


def _dedupe_lines(lines) -> tuple[list[str], list[str]]:
    seen: set[str] = set()
    kept: list[str] = []
    removed: list[str] = []
    for line in lines:
        key = " ".join(str(line).split()).casefold()
        if not key:
            continue
        if key in seen:
            removed.append(str(line))
        else:
            seen.add(key)
            kept.append(str(line))
    return kept, removed


def skill_plan(lines, rows, required: set[str], preferred: set[str]) -> dict:
    """Normalise and order existing skill items without adding new skills."""
    lookup = _row_lookup(rows)
    seen: set[str] = set()
    removed: list[str] = []
    normalised: list[dict] = []
    planned: list[str] = []
    for line in lines:
        label, body = "", str(line)
        match = SKILL_LABEL.match(body)
        if match and not re.match(r"https?://", body):
            label, body = match.group(1).strip(), match.group(2)
        items: list[tuple[int, str]] = []
        for raw in SKILL_SPLIT.split(body):
            value, spelling = _normalise_item(raw)
            if not value:
                continue
            key = canonical(value).casefold()
            if key in seen:
                if value not in removed:
                    removed.append(value)
                continue
            seen.add(key)
            if spelling:
                normalised.append({"before": spelling, "after": value})
            items.append((_rank(lookup.get(key), required, preferred), value))
        if not items:
            continue
        items.sort(key=lambda item: -item[0])
        values = [value for _, value in items]
        planned.append(f"{label}: {', '.join(values)}" if label else ", ".join(values))
    return {"original": [str(line) for line in lines], "lines": planned,
            "removed": removed, "normalised": normalised}


def _project_edges(block: dict, rows) -> list[dict]:
    best: dict[str, dict] = {}
    for line in block["lines"]:
        terms = evidence.evidence_terms(line)
        folded = line.casefold()
        for row in rows:
            skill = row["skill"]
            options = _alternatives(skill) or [skill]
            if any(canonical(option) in terms for option in options):
                matched = True
            elif any(option.casefold() in folded for option in options):
                # A literal hit still needs catalogue rules (boundaries, aliases).
                matched = any(mentions(option, line) for option in options)
            else:
                matched = False
            if not matched:
                continue
            demonstrated = any(evidence.implemented(option, line) for option in options)
            current = best.get(skill)
            if current is None or (demonstrated and not current["demonstrated"]):
                best[skill] = {"skill": skill, "demonstrated": demonstrated, "excerpt": line}
    return list(best.values())


def _focus_skills(required: list[str]) -> set[str]:
    from .match import focus_by_requirements
    mapping = focus_by_requirements()
    return set(mapping.get(frozenset(required), set(required)))


def _project_score(edge: dict, required: set[str], preferred: set[str], focus: set[str]) -> int:
    skill = edge["skill"]
    options = set(_alternatives(skill)) or {skill}
    if skill in required or options & focus:
        return (6 if edge["demonstrated"] else 4) if options & focus else (5 if edge["demonstrated"] else 3)
    if skill in preferred:
        return 2 if edge["demonstrated"] else 1
    return 0


def project_plan(project_lines, rows, required: list[str], preferred: list[str]) -> dict:
    """Rank existing project blocks by supported evidence for this target."""
    required_set, preferred_set = set(required), set(preferred)
    focus = _focus_skills(required)
    blocks = evidence.project_blocks(project_lines)
    entries = []
    for index, block in enumerate(blocks):
        edges = _project_edges(block, rows)
        score = sum(_project_score(edge, required_set, preferred_set, focus) for edge in edges)
        demonstrated = [edge["excerpt"] for edge in edges if edge["demonstrated"]]
        title = block["title"] or TITLE_FALLBACK
        entries.append({
            "index": index,
            "title": title,
            "score": score,
            "skills": [edge["skill"] for edge in edges if _project_score(edge, required_set, preferred_set, focus)],
            "evidence": (demonstrated or [edge["excerpt"] for edge in edges])[:3],
            "block": block,
        })
    ordered = sorted(entries, key=lambda entry: (-entry["score"], entry["index"]))
    lines = [line for entry in ordered for line in entry["block"]["lines"]]
    moves = []
    for position, entry in enumerate(ordered):
        if position == entry["index"]:
            continue
        moves.append({
            "title": entry["title"],
            "from": entry["index"],
            "to": position,
            "score": entry["score"],
            "skills": entry["skills"][:5],
            "evidence": entry["evidence"],
            "reason": (f"Prioritised for this target: {', '.join(entry['skills'][:3])}."
                       if entry["skills"] else
                       "No target evidence in this project; kept unchanged for completeness."),
        })
    original = [entry["title"] for entry in entries]
    proposed = [entry["title"] for entry in ordered]
    return {
        "lines": lines,
        "indices": [entry["index"] for entry in ordered],
        "original": original,
        "proposed": proposed,
        "moves": moves,
        "changed": original != proposed,
        "scores": {entry["title"]: entry["score"] for entry in entries},
    }


def _rows(snapshot: dict) -> tuple[list[dict], list[str], list[str]]:
    report = evidence.report(snapshot)
    rows = report["required"] + report["preferred"]
    required = list(snapshot.get("target", {}).get("required", []))
    preferred = [skill for skill in snapshot.get("target", {}).get("preferred", [])
                 if skill not in required]
    return rows, required, preferred


def _plan(snapshot: dict, rows=None, required=None, preferred=None) -> dict:
    sections = {key: [str(line) for line in (value or []) if str(line).strip()]
                for key, value in (snapshot.get("sections") or {}).items()}
    if rows is None:
        rows, required, preferred = _rows(snapshot)
    required = list(required or [])
    preferred = [skill for skill in (preferred or []) if skill not in required]
    projects = project_plan(sections.get("projects", []), rows, required, preferred)
    skills = skill_plan(sections.get("skills", []), rows, set(required), set(preferred))
    proposed = {**sections, "projects": projects["lines"], "skills": skills["lines"]}
    duplicates = {}
    for section in DEDUPE_SECTIONS:
        kept, removed = _dedupe_lines(proposed.get(section, []))
        if removed:
            duplicates[section] = removed
            proposed[section] = kept
    return {
        "sections": sections,
        "proposed": proposed,
        "projects": projects,
        "skills": skills,
        "duplicates": duplicates,
        "required": required,
        "preferred": preferred,
        "rows": rows,
    }


def _ats(before: dict | None, snapshot: dict, proposed: dict, required, preferred) -> dict:
    from .match import ats_checks
    after = ats_checks(
        {"raw": snapshot.get("original", ""), "sections": proposed,
         "column_pages": snapshot.get("column_pages", []),
         "decisions": snapshot.get("decisions", {})},
        {"required": required, "preferred": preferred},
    )
    before_score = (before or {}).get("score")
    return {
        "before": {
            "score": before_score,
            "format_score": (before or {}).get("format_score"),
            "keyword_score": (before or {}).get("keyword_score"),
        },
        "after": {
            "score": after.get("score"),
            "format_score": after.get("format_score"),
            "keyword_score": after.get("keyword_score"),
        },
        "changed": before_score is not None and before_score != after.get("score"),
        "explanation": ("Reordering and normalising existing lines does not change the "
                        "reviewed facts. A different ATS estimate only reflects layout or "
                        "keyword detection on the same content."),
    }


def _excluded(rows, required) -> list[dict]:
    required = set(required)
    return [
        {"skill": row["skill"],
         "reason": ("Related evidence requires verification before adding this skill."
                    if row.get("primary_state") == "verify" else
                    "No supporting evidence was found. It was not added to the résumé.")}
        for row in rows
        if row["skill"] in required and row.get("primary_state", row.get("evidence_state")) in {"missing", "verify"}
    ]


def propose(snapshot: dict, insight: dict | None = None) -> dict:
    """Return proposed ordering, normalisation and a before/after ATS comparison."""
    rows = (insight or {}).get("rows")
    required = (insight or {}).get("required")
    preferred = (insight or {}).get("preferred")
    plan = _plan(snapshot, rows, required, preferred)
    sections = plan["proposed"]
    preserved = {
        key: [line for line in sections.get(key, []) if line]
        for key in ("header", "education", "coursework", "certifications", "achievements", "experience")
    }
    ats = _ats((insight or {}).get("ats"), snapshot, sections, plan["required"], plan["preferred"])
    return {
        "sections": sections,
        "projects": plan["projects"],
        "skills": plan["skills"],
        "duplicates": plan["duplicates"],
        "preserved": preserved,
        "excluded": _excluded(plan["rows"], plan["required"]),
        "ats": ats,
        "readiness": {
            "before": (insight or {}).get("readiness"),
            "after": (insight or {}).get("readiness"),
            "unchanged": True,
            "explanation": "Tailoring reorders and normalises reviewed content only. "
                           "Career readiness is not recalculated from presentation.",
        },
    }


def extra_proposals(snapshot: dict, rows=None, required=None, preferred=None) -> list[dict]:
    """Approval items that reuse the existing ``order:``/``dedupe:`` keys."""
    plan = _plan(snapshot, rows, required, preferred)
    items = []
    if plan["projects"]["changed"]:
        moves = plan["projects"]["moves"]
        items.append({
            "key": "order:projects",
            "label": "Prioritise relevant projects",
            "before": "\n".join(plan["sections"].get("projects", [])),
            "after": "\n".join(plan["projects"]["lines"]),
            "reason": "; ".join(move["reason"] for move in moves) or
                      "Reorder existing projects by target evidence.",
            "evidence": "; ".join(move["evidence"][0] for move in moves if move["evidence"]),
            "kind": "order",
            "section": "projects",
            "indices": plan["projects"]["indices"],
        })
    if (plan["sections"].get("skills", []) != plan["skills"]["lines"]):
        reasons = []
        if plan["skills"]["normalised"]:
            reasons.append("Normalised " + ", ".join(
                f"{item['before']} → {item['after']}" for item in plan["skills"]["normalised"][:4]))
        if plan["skills"]["removed"]:
            reasons.append("Removed duplicate " + ", ".join(plan["skills"]["removed"][:4]))
        items.append({
            "key": "order:skills",
            "label": "Order and normalise existing skills",
            "before": "\n".join(plan["sections"].get("skills", [])),
            "after": "\n".join(plan["skills"]["lines"]),
            "reason": "; ".join(reasons) or "Order existing skills by target relevance.",
            "evidence": "Only skills already present in the reviewed résumé are kept.",
            "kind": "order",
            "section": "skills",
        })
    for section, removed in plan["duplicates"].items():
        items.append({
            "key": f"dedupe:{section}",
            "label": f"Remove duplicate {section} lines",
            "before": "\n".join(plan["sections"].get(section, [])),
            "after": "\n".join(plan["proposed"].get(section, [])),
            "reason": "Exact duplicate lines removed: " + "; ".join(removed[:5]),
            "evidence": "",
            "kind": "dedupe",
            "section": section,
        })
    return items
