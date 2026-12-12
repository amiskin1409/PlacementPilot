"""Explainable résumé–role matching, ATS checks and readiness scoring.

The original evidence review answers "what proof exists for this skill?".
This module answers the student-facing questions: "how close am I to this
role, what is weak, and what should I do next?".
"""
from __future__ import annotations

import re

from . import evidence
from .catalog import RELATED, cached_skill_scan, skill_identity, category, distinct, mentions, related_credit, role as role_pack

from .metrics import measurements
FIRST_PERSON = re.compile(r"\b(i|me|my|mine)\b", re.I)


def profile_snapshot(profile: dict | None) -> dict:
    profile = profile or {}
    return {
        "sections": profile.get("sections", {}) or {},
        "decisions": profile.get("decisions", {}) or {},
        "original": profile.get("raw", "") or "",
        "column_pages": profile.get("column_pages", []),
        "target": profile.get("target", {"required": [], "preferred": []}),
    }


def _strength(exact: float, credit: float, excerpt: str) -> str:
    if exact >= 1:
        return "strong" if measurements(excerpt or "") else "demonstrated"
    if exact >= 0.5:
        return "claimed"
    if credit > 0:
        return "related"
    return "missing"


def reviewed_text(snapshot: dict) -> str:
    """Search reviewed content, falling back to raw text for unsectioned imports."""
    sections = snapshot.get("sections", {}) or {}
    lines = [str(line) for values in sections.values() for line in (values or []) if str(line).strip()]
    notes = [
        decision.get("detail", "")
        for decision in (snapshot.get("decisions", {}) or {}).values()
        if decision.get("kind") == "confirmed" and decision.get("detail")
    ]
    if not sections:
        lines = [snapshot.get("original") or snapshot.get("raw") or ""]
    return "\n".join([*lines, *notes]).strip()


@cached_skill_scan
def skill_rows(snapshot: dict, skills: list[str], assumptions: dict | None = None,
               evidence_cache: dict | None = None) -> list[dict]:
    """Evaluate every target skill with keyword presence and evidence credit.

    ``present`` answers the ATS question ("does the résumé mention it?").
    ``credit`` answers the coaching question ("is it backed by a concrete
    project or experience bullet?"). They are intentionally separate.
    """
    snapshot = profile_snapshot(snapshot) if "sections" not in snapshot else {
        **snapshot,
        "decisions": snapshot.get("decisions", {}),
        "original": snapshot.get("original", ""),
    }
    text = reviewed_text(snapshot)
    skills_section = (snapshot.get("sections", {}) or {}).get("skills", []) or []
    exact_points: dict[str, float] = {}
    records: dict[str, dict] = {}
    cache = {} if evidence_cache is None else evidence_cache

    def evaluate_once(skill):
        if skill not in cache:
            cache[skill] = evidence.evaluate(skill, snapshot)
        return cache[skill]

    for skill in skills:
        row = evaluate_once(skill)
        exact_points[skill] = row["points"]
        records[skill] = row
    for skill in skills:
        for neighbour in RELATED.get(skill, {}):
            if neighbour not in exact_points:
                exact_points[neighbour] = evaluate_once(neighbour)["points"]
    for skill, level in (assumptions or {}).items():
        exact_points[skill] = max(exact_points.get(skill, 0), 1 if level == "project" else 0.5)
        if skill in records:
            records[skill] = {**records[skill], "points": exact_points[skill]}
    rows = []
    for skill in skills:
        row = records[skill]
        related, via = related_credit(skill, exact_points)
        credit = round(min(1.0, max(row["points"], related)), 2)
        present = bool(mentions(skill, text)) or row["points"] > 0
        listed = any(mentions(skill, str(line)) for line in skills_section)
        rows.append(
            {
                "skill": skill,
                "category": category(skill),
                "identity": skill_identity(skill),
                "exact": row["points"],
                "related": related,
                "related_via": via,
                "credit": credit,
                "present": present,
                "listed": listed,
                "strength": _strength(row["points"], credit, row["excerpt"]),
                "level": row["level"],
                "level_label": row["level_label"],
                "verification": row["verification"],
                "excerpt": row["excerpt"],
                "source": row["source"],
                "project": row.get("project", ""),
                "why": row["why"],
                "decision": row.get("decision", {}),
            }
        )
    return rows


def project_evidence(snapshot: dict, skills: list[str]) -> list[dict]:
    projects = []
    for block in evidence.project_blocks(snapshot.get("sections", {}).get("projects", [])):
        edges = []
        for line in block["lines"]:
            if evidence.UNSUPPORTED.search(line):
                continue
            for skill in skills:
                if mentions(skill, line):
                    edges.append({"skill": skill, "excerpt": line,
                                  "kind": "demonstrated" if evidence.concrete(line) else "mentioned"})
        if edges:
            projects.append({**evidence.describe_project(block), "title": block["title"] or "Untitled project",
                             "evidence": edges})
    return projects


def _ats_score(items: list[dict]) -> int:
    total = sum(c["weight"] for c in items)
    earned = sum(c["weight"] for c in items if c["pass"])
    return round(100 * earned / total) if total else 0


def ats_checks(profile: dict, target: dict | None = None) -> dict:
    """Two explainable groups: how parsable the résumé is, and how well it
    matches the target. This is a checklist, not a real ATS.

    The keyword group is only scored when a target exists, so the profile
    preview can show a format score before the student picks a role.
    """
    source_text = profile.get("raw", "") or ""
    sections = profile.get("sections", {}) or {}
    lines = [line.strip() for values in sections.values() for line in values if str(line).strip()]
    raw = reviewed_text(profile)
    words = re.findall(r"[A-Za-z0-9+#.-]+", raw)
    format_checks: list[dict] = []

    def has(key: str) -> bool:
        return any(str(line).strip() for line in (sections.get(key) or []))

    def add(group: str, key: str, label: str, ok: bool, detail: str, fix: str,
            weight: int = 1, value: float | None = None):
        item = {
            "key": key, "label": label, "pass": bool(ok), "detail": detail,
            "fix": fix if not ok else "",
            "weight": weight, "group": group,
        }
        if value is not None:
            item["value"] = value
        (format_checks if group == "format" else keyword_checks).append(item)

    keyword_checks: list[dict] = []

    add("format", "contact", "Contact email",
        bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", raw)),
        "A recruiter can reach you by email.", "Add a professional email address in the header.", 2)
    add("format", "phone", "Phone number",
        bool(re.search(r"(\+?\d[\d\s().-]{8,}\d)", raw)),
        "A phone number appears near the top.", "Add a reachable phone number.", 1)
    add("format", "links", "Portfolio or code link",
        evidence.has_portfolio_url(raw),
        "A GitHub, LinkedIn or portfolio link is present.",
        "Add a GitHub/LinkedIn link next to your email.", 2)
    add("format", "length", "Résumé length", 180 <= len(words) <= 950,
        f"{len(words)} words. Aim for 250–800 for a one-page student résumé.",
        "Trim to one page (250–800 words)." if len(words) > 950 else "Add more detail: aim for 250+ words.", 2)
    add("format", "sections", "Core sections",
        has("education") and has("skills") and (has("projects") or has("experience")),
        "Education, Skills and Projects/Experience are present.",
        "Add clearly labelled Education, Skills and Projects sections.", 3)
    headings = sum(1 for key in ("education", "skills", "projects", "experience",
                                 "achievements", "certifications") if has(key))
    add("format", "headings", "Recognisable headings", headings >= 3,
        f"{headings} standard section headings detected.",
        "Use standard headings so parsers can find your sections.", 2)
    month = bool(re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b", raw, re.I))
    year = bool(re.search(r"\b(19|20)\d{2}\b", raw))
    year_range = bool(re.search(r"\b(19|20)\d{2}\b\s*(?:-|–|—|to)\s*\b(19|20)\d{2}\b", raw, re.I))
    add("format", "dates", "Dates and years", year and (month or year_range),
        "Education or experience dates are present.",
        "Add month–year ranges or year ranges for education and experience.", 2)
    verbs = len(set(m.group(1).lower() for m in evidence.ACTION.finditer(raw)))
    add("format", "verbs", "Action verbs", verbs >= 5,
        f"{verbs} distinct action verbs found.", "Start bullets with verbs such as Built, Designed, Implemented.", 2)
    metric_lines = sum(
        1 for key in ("experience", "projects", "achievements") for line in sections.get(key, [])
        if measurements(line)
    )
    add("format", "metrics", "Measurable impact", metric_lines >= 3,
        f"{metric_lines} lines contain a number or measurable result.",
        "Add impact metrics (users, %, requests, time saved) to at least three bullets.", 3)
    long_lines = [line for line in lines if len(line.split()) > 38]
    add("format", "bullets", "Readable bullets", len(long_lines) <= 2,
        f"{len(long_lines)} bullets are longer than 38 words.",
        "Split long bullets; keep each under ~38 words.", 1)
    first = len(FIRST_PERSON.findall(raw))
    add("format", "voice", "Professional voice", first <= 3,
        f"{first} first-person words found.",
        "Prefer implied first person: start with 'Built…' instead of 'I built…'.", 1)
    duplicates = len(lines) - len({line.casefold() for line in lines})
    add("format", "duplicates", "No duplicate lines", duplicates == 0,
        f"{duplicates} repeated line(s) found.",
        "Remove repeated bullets or skills.", 1)
    risky = len(re.findall(r"[|\t]", source_text))
    indented = len(re.findall(r"^\s{4,}\S", source_text, re.M))
    column_pages = profile.get("column_pages") or []
    add("format", "layout", "Simple layout",
        not column_pages and risky <= 2 and indented <= 3,
        f"Overlapping PDF columns detected on pages {column_pages}." if column_pages else
        f"{risky} pipe/tab character(s) and {indented} heavily indented line(s) found.",
        "Avoid tables and columns; use one column with plain bullets.", 2)

    target = target or {}
    required = distinct(target.get("required", []))
    preferred = [skill for skill in distinct(target.get("preferred", [])) if skill not in required]
    for group, skills, weight in (("required", required, 3), ("preferred", preferred, 1)):
        if not skills:
            continue
        missing = [skill for skill in skills if not mentions(skill, raw)]
        matched = len(skills) - len(missing)
        percentage = 100 * matched / len(skills)
        add("keyword", group + "_coverage", group.title() + " keywords", not missing,
            f"{matched} of {len(skills)} appear in the reviewed résumé.",
            "Missing terms: " + ", ".join(missing) + ". Include only skills you have used.",
            weight, percentage)

    format_score = _ats_score(format_checks)
    format_weight = sum(item["weight"] for item in format_checks)
    for item in format_checks:
        item["deducted_points"] = 0 if item["pass"] else round(100 * item["weight"] / format_weight, 2)
        if not item["pass"] and item["key"] in {"contact", "phone", "links", "sections", "dates"}:
            item["detail"] = {
                "contact": "No email address found in the reviewed text.",
                "phone": "No phone number detected in the reviewed text.",
                "links": "No qualifying portfolio or profile URL detected.",
                "sections": "One or more core sections are empty.",
                "dates": "No recognised date range found.",
            }[item["key"]]
    keyword_score = None
    if keyword_checks:
        keyword_weight = sum(item["weight"] for item in keyword_checks)
        for item in keyword_checks:
            item["deducted_points"] = round((100 - item["value"]) * item["weight"] / keyword_weight, 2)
        keyword_score = round(sum(item["value"] * item["weight"] for item in keyword_checks)
                              / sum(item["weight"] for item in keyword_checks))
    return {
        "score": round((format_score + keyword_score) / 2) if keyword_score is not None else format_score,
        "format_score": format_score,
        "keyword_score": keyword_score,
        "checks": format_checks + keyword_checks,
        "format": {"score": format_score, "checks": format_checks},
        "keyword": {"score": keyword_score, "checks": keyword_checks} if keyword_checks else None,
    }


@cached_skill_scan
def insights(snapshot: dict, pack: dict | None = None, *, assumptions: dict | None = None,
             evidence_cache: dict | None = None) -> dict:
    snapshot = {**snapshot, "decisions": snapshot.get("decisions", {}), "original": snapshot.get("original", "")}
    target = snapshot.get("target", {}) or {}
    required = list(target.get("required", []))
    preferred = list(target.get("preferred", []))
    # A saved analysis already carries its reviewed target. Only fall back to
    # the role pack when the target is genuinely empty, otherwise switching
    # the global role selector would silently rewrite the analysis scores.
    if pack and not (required or preferred):
        if not required:
            required = list(pack.get("required", []))
        if not preferred:
            preferred = list(pack.get("preferred", []))

    rows = skill_rows(snapshot, required + [s for s in preferred if s not in required], assumptions, evidence_cache)
    required_rows = [r for r in rows if r["skill"] in required]
    preferred_rows = [r for r in rows if r["skill"] in preferred and r["skill"] not in required]

    def coverage(items: list[dict]) -> float | None:
        """Percentage of target skills mentioned anywhere in the résumé.

        This is the number a keyword-based ATS reports, so it stays close to
        the score students see in external checkers. Evidence quality is
        reported separately as ``evidence_score``.
        """
        if not items:
            return None
        return round(100 * sum(1 for r in items if r["present"]) / len(items), 1)

    def evidence_pct(items: list[dict]) -> float | None:
        if not items:
            return None
        return round(100 * sum(r["credit"] for r in items) / len(items), 1)

    ats = ats_checks(
        {
            "raw": snapshot.get("original", ""),
            "column_pages": snapshot.get("column_pages", []),
            "sections": snapshot.get("sections", {}),
            "decisions": snapshot.get("decisions", {}),
        },
        {"required": required, "preferred": preferred},
    )
    required_score = coverage(required_rows)
    preferred_score = coverage(preferred_rows)
    required_evidence = evidence_pct(required_rows)
    preferred_evidence = evidence_pct(preferred_rows)
    exact_required = round(100 * sum(r["exact"] for r in required_rows) / len(required_rows), 1) if required_rows else None

    evidence_score = round(100 * sum(r["credit"] for r in rows) / len(rows), 1) if rows else 0
    # Use the available target groups. An omitted group carries no penalty.
    weighted = [(score, weight) for score, weight in ((required_score, 3), (preferred_score, 1))
                if score is not None]
    role_fit = round(max(0.0, min(100.0, sum(score * weight for score, weight in weighted) /
                     sum(weight for _, weight in weighted))), 1) if weighted else 0

    projects = project_evidence(snapshot, [row["skill"] for row in rows])
    demonstrated_projects = {project["title"].casefold() for project in projects
                             if any(edge["kind"] == "demonstrated" for edge in project["evidence"])}
    project_score = min(100, len(demonstrated_projects) * 50)
    components = [
        ("Mandatory evidence", required_evidence, 55), ("Preferred evidence", preferred_evidence, 15),
        ("Required keywords", required_score, 10), ("Relevant projects", project_score, 15),
        ("Résumé format", ats["format_score"], 5),
    ]
    # Only components that apply are included. Normalised weight = original
    # weight / sum of applicable weights, so an absent optional group cannot
    # inflate or deflate the result. Missing required evidence stays at 0 and
    # remains in the denominator.
    weight_sum = sum(weight for _, value, weight in components if value is not None)
    breakdown = [{"label": label, "score": value, "original_weight": weight,
                  "weight": round(weight / weight_sum, 4)}
                 for label, value, weight in components if rows and value is not None]
    readiness = round(max(0.0, min(100.0, sum(item["score"] * item["weight"] for item in breakdown))), 1) if breakdown else None
    unknown = sorted({row["skill"] for row in rows if row["identity"]["status"] == "provisional" and " or " not in row["skill"].lower()})
    alternatives = [row["skill"] for row in rows if " or " in row["skill"].lower()]

    strengths = sorted(
        [r for r in rows if r["present"] and r["credit"] >= 0.75],
        key=lambda r: (0 if r["skill"] in required else 1, -r["credit"], -r["exact"]),
    )
    gaps = sorted(
        [r for r in rows if not r["present"] or r["credit"] < 0.75],
        key=lambda r: (0 if r["skill"] in required else 1, 0 if not r["present"] else 1, r["credit"]),
    )
    next_actions = []
    missing_required = [r["skill"] for r in rows if r["skill"] in required and not r["present"]]
    if missing_required:
        next_actions.append(
            "Required skills not found in your résumé: " + ", ".join(missing_required[:5]) +
            ". Add them only if you have used them."
        )
    weak_required = [r["skill"] for r in rows
                     if r["skill"] in required and r["present"] and r["credit"] < 0.75]
    if weak_required:
        next_actions.append(
            "Show these required skills inside a project or experience bullet: " +
            ", ".join(weak_required[:5]) + "."
        )
    missing_preferred = [r["skill"] for r in rows
                         if r["skill"] not in required and not r["present"]]
    if missing_preferred:
        next_actions.append(
            "Optional boosters not found: " + ", ".join(missing_preferred[:4]) +
            ". Add one only if you have used it."
        )
    if project_score < 50:
        next_actions.append("Add at least two concrete projects with a measurable outcome.")
    failed_ats = [c["label"] for c in ats["checks"] if not c["pass"]]
    if failed_ats:
        next_actions.append("Fix résumé basics: " + ", ".join(failed_ats[:4]) + ".")
    if not next_actions:
        next_actions.append("Take a timed mock test, then book a live mock interview.")

    return {
        "role_fit": role_fit,
        "readiness": readiness,
        "readiness_insufficient": readiness is None,
        "review_clauses": [item for item in target.get("review", []) if item.strip()],
        "readiness_components": breakdown,
        "unknown_requirements": unknown,
        "alternative_groups": alternatives,
        "project_evidence": projects,
        "required_score": required_score,
        "preferred_score": preferred_score,
        "required_evidence": required_evidence,
        "preferred_evidence": preferred_evidence,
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
    # Job matching is keyword-based, like the ATS that will read the résumé.
    # Evidence strength is returned separately so the UI can explain gaps.
    fit = round(100 * sum(1 for r in rows if r["present"]) / len(rows), 1) if rows else 0
    matched = [r["skill"] for r in rows if r["present"]]
    partial = [r["skill"] for r in rows if not r["present"] and r["related"] > 0]
    missing = [r["skill"] for r in rows if not r["present"] and r["related"] == 0]
    return {
        "fit": fit,
        "matched": matched,
        "partial": partial,
        "missing": missing,
        "rows": rows,
        "reasons": [
            f"Found in your résumé: {', '.join(matched)}" if matched else "No matching keywords yet.",
            f"Related proof: {', '.join(partial)}" if partial else "",
            f"Not found: {', '.join(missing)}" if missing else "",
        ],
    }


def role_fit(profile: dict, role_id: str, *, evidence_cache: dict | None = None) -> dict:
    pack = role_pack(role_id)
    snapshot = profile_snapshot(profile)
    snapshot["target"] = {
        "required": pack.get("required", []) if pack else [],
        "preferred": pack.get("preferred", []) if pack else [],
    }
    return insights(snapshot, pack, evidence_cache=evidence_cache)


def _fit_band(score: float) -> str:
    if score >= 80:
        return "Strong match"
    if score >= 60:
        return "Promising"
    if score >= 40:
        return "Developing"
    return "Early"


@cached_skill_scan
def role_fit_breakdown(profile: dict) -> dict:
    """Rank every role pack for this profile.

    This powers the "your résumé is for data science" moment on Prepare: the
    student sees all roles at once and can switch the target in one click.
    """
    from .catalog import roles

    results = []
    evidence_cache = {}
    for rid, pack in roles().items():
        insight = role_fit(profile, rid, evidence_cache=evidence_cache)
        demonstrated = [r["skill"] for r in insight["rows"] if r["skill"] in pack["required"] and r["exact"] == 1]
        missing = [r["skill"] for r in insight["rows"] if r["skill"] in pack["required"] and not r["present"]]
        results.append(
            {
                "id": rid,
                "name": pack["name"],
                "summary": pack["summary"],
                "fit": insight["role_fit"],
                "band": _fit_band(insight["role_fit"]),
                "demonstrated_required": demonstrated,
                "missing_required": missing,
                "explanation": (f"{len(demonstrated)} of {len(pack['required'])} mandatory requirements demonstrated. "
                                f"{len(missing)} mandatory requirements missing."),
                "readiness": insight["readiness"],
                "required_score": insight["required_score"],
                "preferred_score": insight["preferred_score"],
                "ats_score": insight["ats"]["score"],
                "format_score": insight["ats"]["format_score"],
                "keyword_score": insight["ats"]["keyword_score"],
                "found": [row["skill"] for row in insight["rows"]
                          if row["present"] and row["credit"] >= 0.75][:6],
                "strengths": [row["skill"] for row in insight["strengths"][:4]],
                "gaps": [row["skill"] for row in insight["rows"] if not row["present"]][:6],
                "weak": [row["skill"] for row in insight["rows"]
                         if row["present"] and row["credit"] < 0.75][:4],
            }
        )
    results.sort(key=lambda item: item["fit"], reverse=True)
    paths = []
    # Only suggest a path if the candidate has evidence for one of its requirements.
    for kind, minimum, maximum in (("Closest evidence match", 0, 0), ("Adjacent role", 1, 2), ("Stretch role", 3, None)):
        options = [r for r in results if r["demonstrated_required"] and len(r["missing_required"]) >= minimum
                   and (maximum is None or len(r["missing_required"]) <= maximum)]
        if options:
            choice = max(options, key=lambda r: (r["readiness"], len(r["demonstrated_required"])))
            paths.append({"kind": kind, "role": choice["id"], "name": choice["name"],
                          "demonstrated": choice["demonstrated_required"], "missing": choice["missing_required"]})
    recommendations = sorted(results, key=lambda r: (-r["readiness"], len(r["missing_required"]), r["id"]))[:5]
    return {"recommendations": recommendations, "best": results[0] if results else None, "roles": results, "paths": paths}


def recommend_role(profile: dict) -> dict | None:
    best = role_fit_breakdown(profile)["recommendations"][0] if profile else None
    if not best:
        return None
    return {"id": best["id"], "name": best["name"], "fit": best["fit"]}
