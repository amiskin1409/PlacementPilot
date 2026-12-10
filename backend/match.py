"""Explainable résumé–role matching, ATS checks and readiness scoring.

The original evidence review answers "what proof exists for this skill?".
This module answers the student-facing questions: "how close am I to this
role, what is weak, and what should I do next?".
"""
from __future__ import annotations

import re

from . import evidence
from .catalog import category, related_credit, role as role_pack, skills_in

METRIC = re.compile(r"(\d+(?:\.\d+)?\s?%|\b\d{2,}\b|₹|\$|\busers?\b|\brequests?\b)", re.I)
FIRST_PERSON = re.compile(r"\b(i|me|my|mine)\b", re.I)


def profile_snapshot(profile: dict | None) -> dict:
    profile = profile or {}
    return {
        "sections": profile.get("sections", {}) or {},
        "decisions": profile.get("decisions", {}) or {},
        "original": profile.get("raw", "") or "",
        "target": profile.get("target", {"required": [], "preferred": []}),
    }


def _strength(exact: float, credit: float, excerpt: str) -> str:
    if exact >= 1:
        return "strong" if METRIC.search(excerpt or "") else "demonstrated"
    if exact >= 0.5:
        return "claimed"
    if credit > 0:
        return "related"
    return "missing"


def skill_rows(snapshot: dict, skills: list[str]) -> list[dict]:
    """Evaluate every target skill with exact and related evidence credit."""
    snapshot = profile_snapshot(snapshot) if "sections" not in snapshot else {
        **snapshot,
        "decisions": snapshot.get("decisions", {}),
        "original": snapshot.get("original", ""),
    }
    exact_points: dict[str, float] = {}
    records: dict[str, dict] = {}
    for skill in skills:
        row = evidence.evaluate(skill, snapshot)
        exact_points[skill] = row["points"]
        records[skill] = row
    rows = []
    for skill in skills:
        row = records[skill]
        related, via = related_credit(skill, exact_points)
        credit = round(min(1.0, max(row["points"], related)), 2)
        rows.append(
            {
                "skill": skill,
                "category": category(skill),
                "exact": row["points"],
                "related": related,
                "related_via": via,
                "credit": credit,
                "strength": _strength(row["points"], credit, row["excerpt"]),
                "excerpt": row["excerpt"],
                "source": row["source"],
                "why": row["why"],
                "decision": row.get("decision", {}),
            }
        )
    return rows


def ats_checks(profile: dict) -> dict:
    raw = profile.get("raw", "") or ""
    sections = profile.get("sections", {}) or {}
    lines = [line.strip() for values in sections.values() for line in values if str(line).strip()]
    words = re.findall(r"[A-Za-z0-9+#.-]+", raw)
    checks = []

    def has(key: str) -> bool:
        return any(str(line).strip() for line in (sections.get(key) or []))

    def add(key: str, label: str, ok: bool, detail: str, weight: int = 1):
        checks.append({"key": key, "label": label, "pass": bool(ok), "detail": detail, "weight": weight})

    add("contact", "Contact details", bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", raw)),
        "Add a professional email address.", 2)
    add("phone", "Phone number", bool(re.search(r"(\+?\d[\d\s().-]{8,}\d)", raw)),
        "Recruiters need a reachable phone number.", 1)
    add("links", "Portfolio or code link", bool(re.search(r"github|gitlab|linkedin|portfolio|behance", raw, re.I)),
        "Link GitHub, LinkedIn or a portfolio.", 2)
    add("length", "Resume length", 180 <= len(words) <= 950,
        f"{len(words)} words. Aim for 250–800 words for a one-page student résumé.", 2)
    add("sections", "Core sections", has("education") and has("skills")
        and (has("projects") or has("experience")),
        "Include Education, Skills and Projects or Experience.", 3)
    verbs = len(set(m.group(1).lower() for m in evidence.ACTION.finditer(raw)))
    add("verbs", "Action verbs", verbs >= 5, f"{verbs} distinct action verbs found. Aim for 6+.", 2)
    metric_lines = sum(1 for line in lines if METRIC.search(line))
    add("metrics", "Measurable impact", metric_lines >= 3,
        f"{metric_lines} lines contain a number or measurable result. Add impact metrics.", 3)
    long_lines = [line for line in lines if len(line.split()) > 38]
    add("bullets", "Readable bullets", len(long_lines) <= 2,
        "Keep most bullets under 38 words.", 1)
    first = len(FIRST_PERSON.findall(raw))
    add("voice", "Professional voice", first <= 3,
        f"{first} first-person words. Prefer implied first person: 'Built…'.", 1)
    found_skills = len(skills_in(raw))
    add("keywords", "Skill keywords", found_skills >= 6,
        f"{found_skills} recognisable skills detected. Mirror the job description where truthful.", 2)

    total = sum(c["weight"] for c in checks)
    earned = sum(c["weight"] for c in checks if c["pass"])
    score = round(100 * earned / total) if total else 0
    return {"score": score, "checks": checks}


def insights(snapshot: dict, pack: dict | None = None) -> dict:
    snapshot = {**snapshot, "decisions": snapshot.get("decisions", {}), "original": snapshot.get("original", "")}
    target = snapshot.get("target", {}) or {}
    required = list(target.get("required", []))
    preferred = list(target.get("preferred", []))
    # A saved analysis already carries its reviewed target. Only fall back to
    # the role pack when the target is genuinely empty, otherwise switching
    # the global role selector would silently rewrite the analysis scores.
    if pack:
        if not required:
            required = list(pack.get("required", []))
        if not preferred:
            preferred = list(pack.get("preferred", []))

    rows = skill_rows(snapshot, required + [s for s in preferred if s not in required])
    required_rows = [r for r in rows if r["skill"] in required]
    preferred_rows = [r for r in rows if r["skill"] in preferred and r["skill"] not in required]

    def pct(items: list[dict]) -> float | None:
        if not items:
            return None
        return round(100 * sum(r["credit"] for r in items) / len(items), 1)

    ats = ats_checks({"raw": snapshot.get("original", ""), "sections": snapshot.get("sections", {})})
    required_score = pct(required_rows)
    preferred_score = pct(preferred_rows)
    exact_required = round(100 * sum(r["exact"] for r in required_rows) / len(required_rows), 1) if required_rows else None

    concrete = sum(1 for line in snapshot.get("sections", {}).get("projects", [])
                   if evidence.concrete(line))
    project_score = min(100, concrete * 25)
    evidence_score = round(100 * sum(r["credit"] for r in rows) / len(rows), 1) if rows else 0
    ats_score = ats["score"]

    fit_parts = [
        (required_score or 0, 0.45),
        (preferred_score or 0, 0.15),
        (evidence_score, 0.15),
        (project_score, 0.10),
        (ats_score, 0.15),
    ]
    role_fit = round(sum(value * weight for value, weight in fit_parts), 1)

    strengths = [r for r in rows if r["credit"] >= 0.75]
    gaps = sorted(
        [r for r in rows if r["credit"] < 0.75],
        key=lambda r: (0 if r["skill"] in required else 1, r["credit"]),
    )
    next_actions = []
    missing_required = [r["skill"] for r in gaps if r["skill"] in required]
    if missing_required:
        next_actions.append("Close required gaps first: " + ", ".join(missing_required[:5]) + ".")
    weak_preferred = [r["skill"] for r in gaps if r["skill"] not in required]
    if weak_preferred:
        next_actions.append("Strengthen preferred skills with one small project: " + ", ".join(weak_preferred[:4]) + ".")
    if project_score < 50:
        next_actions.append("Add at least two concrete projects with a measurable outcome.")
    failed_ats = [c["label"] for c in ats["checks"] if not c["pass"]]
    if failed_ats:
        next_actions.append("Fix résumé basics: " + ", ".join(failed_ats[:4]) + ".")
    if not next_actions:
        next_actions.append("Take a timed mock test, then book a live mock interview.")

    return {
        "role_fit": role_fit,
        "required_score": required_score,
        "preferred_score": preferred_score,
        "exact_required_score": exact_required,
        "evidence_score": evidence_score,
        "project_score": project_score,
        "ats": ats,
        "rows": rows,
        "required": required,
        "preferred": preferred,
        "strengths": strengths,
        "gaps": gaps,
        "next_actions": next_actions,
    }


def job_fit(profile: dict, job: dict) -> dict:
    snapshot = profile_snapshot(profile)
    skills = job.get("skills", [])
    rows = skill_rows(snapshot, skills)
    fit = round(100 * sum(r["credit"] for r in rows) / len(rows), 1) if rows else 0
    matched = [r["skill"] for r in rows if r["credit"] >= 0.75]
    partial = [r["skill"] for r in rows if 0.3 <= r["credit"] < 0.75]
    missing = [r["skill"] for r in rows if r["credit"] < 0.3]
    return {
        "fit": fit,
        "matched": matched,
        "partial": partial,
        "missing": missing,
        "rows": rows,
        "reasons": [
            f"Strong evidence: {', '.join(matched)}" if matched else "No strong evidence yet.",
            f"Needs stronger proof: {', '.join(partial)}" if partial else "",
            f"Missing: {', '.join(missing)}" if missing else "",
        ],
    }


def role_fit(profile: dict, role_id: str) -> dict:
    pack = role_pack(role_id)
    snapshot = profile_snapshot(profile)
    snapshot["target"] = {
        "required": pack.get("required", []) if pack else [],
        "preferred": pack.get("preferred", []) if pack else [],
    }
    return insights(snapshot, pack)


def recommend_role(profile: dict) -> dict | None:
    from .catalog import roles

    best, best_score = None, -1.0
    for rid, pack in roles().items():
        score = role_fit(profile, rid)["role_fit"]
        if score > best_score:
            best, best_score = {"id": rid, "name": pack["name"], "fit": score}, score
    return best
