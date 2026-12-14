"""Explainable résumé–role matching, ATS checks and readiness scoring.

The original evidence review answers "what proof exists for this skill?".
This module answers the student-facing questions: "how close am I to this
role, what is weak, and what should I do next?".
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import OrderedDict
from functools import lru_cache
from threading import Lock

from . import evidence, eligibility
from .requirements_parser import normalize_target
from .catalog import DATA, TAXONOMY_VERSION, RELATED, cached_skill_scan, skill_identity, category, distinct, mentions, roles, related_credit, role as role_pack

from .metrics import measurements
FIRST_PERSON = re.compile(r"\b(i|me|my|mine)\b", re.I)


def profile_snapshot(profile: dict | None) -> dict:
    profile = profile or {}
    return {
        "sections": profile.get("sections", {}) or {},
        "decisions": profile.get("decisions", {}) or {},
        "_evidence_index": profile.get("_evidence_index"),
        "_project_sources": profile.get("_project_sources"),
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


def _coaching(skill, state, keyword):
    if state == "verify":
        if skill == "SQL" and not keyword:
            return "Verify SQL", "Related database evidence is available. Verify SQL proficiency with a practical query-writing exercise."
        context = "The literal keyword is absent, but related evidence is available." if not keyword else "The keyword alone needs verification."
        return f"Verify {skill}", f"{context} Verify {skill} with a practical exercise or a genuine implementation example."
    if state == "academic":
        if skill in ("Data Structures", "Algorithms"):
            return f"{skill} has academic evidence", f"Complete a timed {skill} coding exercise and explain your implementation and complexity."
        return f"{skill} has academic evidence", f"Apply {skill} in a small exercise and document what you implemented."
    if state == "associated":
        return f"{skill} is project-associated", f"Describe the part you personally implemented with {skill}, if applicable."
    if state == "listed":
        if skill == "Git":
            return "Git is listed", "Verify Git by creating a branch, making a commit and resolving a merge conflict in a practice repository."
        return f"{skill} is listed", f"Verify {skill} with a practical example you can explain."
    return f"{skill} has no supporting evidence", f"Practise {skill} and add evidence only after you have used it."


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
    if snapshot.get("_evidence_index") is None:
        snapshot["_evidence_index"] = evidence.evidence_index(snapshot)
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
            records[skill] = {**records[skill], "points": exact_points[skill],
                             "level": max(records[skill]["level"], 3 if level == "project" else 1)}
    database_context = bool(re.search(r"\b(?:database quer(?:y|ies)|query tuning|postgresql|sqlite)\b",
                                      evidence.affirmative(text), re.I))
    rows = []
    for skill in skills:
        row = records[skill]
        related, via = related_credit(skill, exact_points)
        credit = round(min(1.0, max(row["points"], related)), 2)
        keyword = mentions(skill, text) or skill in (assumptions or {})
        present = keyword or row["points"] > 0
        listed = any(mentions(skill, str(line)) for line in skills_section)
        state = row["evidence_state"]
        if state == "missing" and (related or keyword or (database_context and "SQL" in skill.split(" or "))):
            state = "verify"
        coaching = None
        if state != "demonstrated":
            title, detail = _coaching(skill, state, keyword)
            coaching = {"title": title, "detail": detail}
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
                "strength": "related" if state == "verify" and not keyword else _strength(row["points"], credit, row["excerpt"]),
                "keyword": keyword,
                "matched_option": row.get("matched_option", skill),
                "evidence_state": row["evidence_state"],
                "primary_state": state,
                "coaching": coaching,
                "level": row["level"],
                "level_label": row["level_label"],
                "verification": row["verification"],
                "excerpt": row["excerpt"],
                "source": row["source"],
                "project": row.get("project", ""),
                "why": ("Related database or skill evidence needs verification." if state == "verify" and not keyword else
                        "Verify the keyword against a concrete activity." if state == "verify" else row["why"]),
                "decision": row.get("decision", {}),
            }
        )
    return rows


def project_sources(snapshot):
    return [(evidence.describe_project(block), [(line, evidence.evidence_terms(line)) for line in block["lines"]])
            for block in evidence.project_blocks(snapshot.get("sections", {}).get("projects", []))]


def project_evidence(snapshot: dict, skills: list[str]) -> list[dict]:
    projects = []
    sources = snapshot.get("_project_sources")
    for block, lines in project_sources(snapshot) if sources is None else sources:
        edges = []
        for line, terms in lines:
            for skill in skills:
                options = [opt for opt in skill.split(" or ") if opt in terms or mentions(opt, line)]
                if options:
                    edges.append({"skill": skill, "options": options, "excerpt": line,
                                  "kind": "demonstrated" if any(evidence.implemented(opt, line) for opt in options) else "mentioned"})
        if edges:
            projects.append({**block, "title": block["title"] or "Untitled project",
                             "evidence": edges})
    return projects


@lru_cache(maxsize=1)
def focus_by_requirements():
    # Historical snapshots carry reviewed slots rather than a stable role ID.
    return {frozenset(pack["required"]): set(pack["projectFocus"]) for pack in roles().values()}


def project_relevance(projects, required):
    """Credit up to two distinct implementations, normalized by mandatory slots."""
    slots = set(required)
    focus = focus_by_requirements().get(frozenset(slots), slots)
    candidates, measured, first_project, focused = {}, {}, {}, {}
    for project in projects:
        project["relevance_points"] = 0.0
        title = " ".join(project["title"].casefold().split())
        first_project.setdefault(title, project)
        claims = candidates.setdefault(title, {})
        for edge in project["evidence"]:
            if edge["kind"] == "demonstrated" and edge["skill"] in slots:
                key = " ".join(dict.fromkeys(re.findall(r"\w+", edge["excerpt"].casefold())))
                claims.setdefault(key, set()).add(edge["skill"])
                if edge["skill"] in focus or focus.intersection(edge["options"]):
                    focused.setdefault(title, set()).add(key)
                if measurements(edge["excerpt"]):
                    measured.setdefault(title, set()).add(key)

    used = set()
    total = 0.0
    for _ in range(2):
        best_points, best_title, best_claims = 0.0, "", {}
        for title, claims in sorted(candidates.items()):
            fresh = {key: skills for key, skills in claims.items() if key not in used}
            covered = set().union(*fresh.values())
            if not focused.get(title, set()).intersection(fresh):
                continue
            detailed = (len(covered) > 1 and len(fresh) > 1) or bool(measured.get(title, set()).intersection(fresh))
            points = 50 * len(covered) / len(slots) * (1 if detailed else 0.5)
            if points > best_points:
                best_points, best_title, best_claims = points, title, fresh
        if not best_claims:
            break
        used.update(best_claims)
        del candidates[best_title]
        first_project[best_title]["relevance_points"] = round(best_points, 2)
        total += best_points
    return round(total, 1)


def mandatory_status(rows, snapshot):
    groups = {key: [] for key in ("demonstrated", "associated", "academic_or_listed", "verify", "missing")}
    for row in rows:
        state = row["primary_state"]
        if state in ("academic", "listed"):
            state = "academic_or_listed"
        groups[state].append(row["skill"])
    return groups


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

    target = normalize_target(target or {})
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

    if not raw.strip():
        for item in format_checks:
            item.update({"pass": False, "detail": "No reviewed résumé text available.", "fix": "Review a résumé first."})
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
        "target_estimate": round((format_score + keyword_score) / 2) if keyword_score is not None else None,
        "score": round((format_score + keyword_score) / 2) if keyword_score is not None else format_score,
        "format_score": format_score,
        "keyword_score": keyword_score,
        "checks": format_checks + keyword_checks,
        "format": {"score": format_score, "checks": format_checks},
        "keyword": {"score": keyword_score, "checks": keyword_checks} if keyword_checks else None,
    }


def coverage(items: list[dict]) -> float | None:
    """Percentage of target skills mentioned anywhere in the résumé.

    This is the number a keyword-based ATS reports, so it stays close to
    the score students see in external checkers. Evidence quality is
    reported separately as ``evidence_score``.
    """
    if not items:
        return None
    return round(100 * sum(1 for r in items if r["keyword"]) / len(items), 1)

def evidence_pct(items: list[dict]) -> float | None:
    if not items:
        return None
    return round(100 * sum(r["exact"] for r in items) / len(items), 1)

def readiness_result(required_rows, preferred_rows, project_score):
    required_evidence = evidence_pct(required_rows)
    preferred_evidence = evidence_pct(preferred_rows)
    supported_keywords = (round(100 * sum(r["keyword"] and r["exact"] > 0 for r in required_rows)
                                / len(required_rows), 1) if required_rows else None)
    components = [
        ("Mandatory evidence", required_evidence, 55), ("Preferred evidence", preferred_evidence, 15),
        ("Supported required keywords", supported_keywords, 10), ("Relevant projects", project_score if required_rows else None, 15),
    ]
    # Only components that apply are included. Normalised weight = original
    # weight / sum of applicable weights, so an absent optional group cannot
    # inflate or deflate the result. Missing required evidence stays at 0 and
    # remains in the denominator.
    weight_sum = sum(weight for _, value, weight in components if value is not None)
    breakdown = [{"label": label, "score": value, "original_weight": weight,
                  "weight": round(weight / weight_sum, 4)}
                 for label, value, weight in components if value is not None]
    readiness = round(max(0.0, min(100.0, sum(item["score"] * item["original_weight"] for item in breakdown) / weight_sum)), 1) if breakdown else None
    return readiness, breakdown


def project_readiness(current, assumptions):
    """Overlay hypothetical row credit while holding reviewed project evidence fixed."""
    groups = ([], [])
    required = set(current["required"])
    remaining = []
    for row in current["rows"]:
        skill = row["skill"]
        if assumptions and row["exact"] < 1:
            levels = [assumptions[name] for name in (skill, *skill.split(" or ")) if name in assumptions]
            if levels:
                row = {**row, "exact": max(row["exact"], 1 if "project" in levels else 0.5), "keyword": True}
        groups[int(skill not in required)].append(row)
        if row["exact"] < 1:
            remaining.append(skill)
    score, _ = readiness_result(*groups, current["project_score"])
    weighted = [(coverage(group), weight) for group, weight in zip(groups, (3, 1)) if group]
    fit = round(sum(v*w for v,w in weighted) / sum(w for _,w in weighted), 1) if weighted else 0
    baseline = current["readiness"]
    return {"current": baseline, "projected": score, "delta": round(score-baseline, 1) if score is not None else None,
            "coverage": fit, "remaining": remaining}


@cached_skill_scan
def insights(snapshot: dict, pack: dict | None = None, *, assumptions: dict | None = None,
             evidence_cache: dict | None = None) -> dict:
    snapshot = {**snapshot, "decisions": snapshot.get("decisions", {}), "original": snapshot.get("original", "")}
    target = normalize_target(snapshot.get("target") or {})
    required = distinct(target.get("required", []))
    preferred = [s for s in distinct(target.get("preferred", [])) if s not in required]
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

    evidence_score = round(100 * sum(r["exact"] for r in rows) / len(rows), 1) if rows else 0
    # Use the available target groups. An omitted group carries no penalty.
    weighted = [(score, weight) for score, weight in ((required_score, 3), (preferred_score, 1))
                if score is not None]
    role_fit = round(max(0.0, min(100.0, sum(score * weight for score, weight in weighted) /
                     sum(weight for _, weight in weighted))), 1) if weighted else 0

    projects = project_evidence(snapshot, [row["skill"] for row in rows])
    project_score = project_relevance(projects, required)
    status = mandatory_status(required_rows, snapshot)
    readiness, breakdown = readiness_result(required_rows, preferred_rows, project_score)
    unknown = sorted({row["skill"] for row in rows if row["identity"]["status"] == "provisional" and " or " not in row["skill"].lower()})
    alternatives = [row["skill"] for row in rows if " or " in row["skill"].lower()]

    strengths = sorted(
        [r for r in rows if r["exact"] >= 1],
        key=lambda r: (0 if r["skill"] in required else 1, -r["credit"], -r["exact"]),
    )
    gaps = sorted(
        [r for r in rows if r["exact"] < 1],
        key=lambda r: (0 if r["skill"] in required else 1, 0 if not r["present"] else 1, r["credit"]),
    )
    conditions = eligibility.assess(target.get("eligibility", []), snapshot.get("sections", {}))
    next_actions = []
    missing_required = status["missing"]
    if "SQL" in status["verify"]:
        next_actions.append("Verify SQL with a query-writing exercise.")
    other_checks = [skill for skill in status["verify"] if skill != "SQL"]
    if other_checks:
        next_actions.append("Check these mandatory skills with a relevant exercise: " + ", ".join(other_checks) + ".")
    if missing_required:
        next_actions.append(
            "Required skills not found in your résumé: " + ", ".join(missing_required[:5]) +
            ". Add them only if you have used them."
        )
    for state, advice in (
        ("academic", "Apply this coursework in a small implementation"),
        ("associated", "Explain your own implementation within the project or work entry"),
        ("listed", "Verify these listed skills with a practical example"),
    ):
        names = [r["skill"] for r in required_rows if r["evidence_state"] == state]
        if names:
            next_actions.append(advice + ": " + ", ".join(names) + ".")
    for condition in conditions:
        if condition["status"] != eligibility.MEETS:
            next_actions.append("Check eligibility: " + condition["condition"])
    missing_preferred = [r["skill"] for r in rows
                         if r["skill"] not in required and r["primary_state"] == "missing"]
    if missing_preferred:
        next_actions.append(
            "Optional boosters not found: " + ", ".join(missing_preferred[:4]) +
            ". Add one only if you have used it."
        )
    if required and project_score < 50:
        next_actions.append("Describe a role-relevant implementation, the mandatory skills you used and how you checked the result.")
    failed_ats = [c["label"] for c in ats["format"]["checks"] if not c["pass"]]
    if failed_ats:
        next_actions.append("Fix résumé basics: " + ", ".join(failed_ats[:4]) + ".")
    if required and projects and not any(p["metrics"] for p in projects):
        next_actions.append("If you measured a project outcome, include the observed result and how you measured it.")
    if not next_actions:
        next_actions.append("Take a timed mock test, then book a live mock interview.")

    return {
        "eligibility": conditions,
        "mandatory_status": status,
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
    partial = [r["skill"] for r in rows if r["primary_state"] == "verify"]
    missing = [r["skill"] for r in rows if r["primary_state"] == "missing"]
    return {
        "fit": fit,
        "matched": matched,
        "partial": partial,
        "missing": missing,
        "rows": rows,
        "reasons": [
            f"Found in your résumé: {', '.join(matched)}" if matched else "No matching keywords yet.",
            f"Requires verification: {', '.join(partial)}" if partial else "",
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
    snapshot = profile_snapshot(profile)
    profile = {**profile, "_evidence_index": evidence.evidence_index(snapshot), "_project_sources": project_sources(snapshot)}
    evidence_cache = {}
    for rid, pack in roles().items():
        insight = role_fit(profile, rid, evidence_cache=evidence_cache)
        status = insight["mandatory_status"]
        demonstrated = status["demonstrated"]
        missing = status["missing"]
        results.append(
            {
                "id": rid,
                "name": pack["name"],
                "summary": pack["summary"],
                "fit": insight["role_fit"],
                "band": _fit_band(insight["readiness"]),
                "demonstrated_required": demonstrated,
                "missing_required": missing,
                "mandatory_status": status,
                "breakdown": insight["readiness_components"],
                "evidence": [{k: r[k] for k in ("skill", "matched_option", "evidence_state", "excerpt", "source", "project")}
                             for r in insight["rows"] if r["level"]],
                "missing_preferred": [r["skill"] for r in insight["rows"]
                                      if r["skill"] in pack["preferred"] and r["primary_state"] == "missing"],
                "projects": [{"title": project["title"], "relevance_points": project["relevance_points"],
                              "demonstrated": distinct([edge["skill"] for edge in project["evidence"]
                                                        if edge["kind"] == "demonstrated"])}
                             for project in insight["project_evidence"]],
                "actions": insight["next_actions"],
                "explanation": (f"{len(demonstrated)} of {len(pack['required'])} mandatory requirements demonstrated. "
                                f"{len(pack['required']) - len(missing) - len(demonstrated)} await verification. {len(missing)} missing."),
                "readiness": insight["readiness"],
                "required_score": insight["required_score"],
                "preferred_score": insight["preferred_score"],
                "ats_score": insight["ats"]["score"],
                "format_score": insight["ats"]["format_score"],
                "keyword_score": insight["ats"]["keyword_score"],
                "found": [row["skill"] for row in insight["rows"]
                          if row["present"] and row["credit"] >= 0.75][:6],
                "strengths": [row["skill"] for row in insight["strengths"][:4]],
                "gaps": [row["skill"] for row in insight["rows"] if row["primary_state"] == "missing"][:6],
                "weak": [row["skill"] for row in insight["rows"]
                         if row["present"] and row["credit"] < 0.75][:4],
            }
        )
    def rank_key(item):
        status = item["mandatory_status"]
        unsupported = len(status["missing"]) + len(status["verify"])
        total = sum(len(group) for group in status.values())
        return -item["readiness"], unsupported / total, item["id"]

    results.sort(key=rank_key)
    paths = []
    # Only suggest a path if the candidate has evidence for one of its requirements.
    for kind, minimum, maximum in (("Closest evidence match", 0, 0), ("Adjacent role", 1, 2), ("Stretch role", 3, None)):
        options = [r for r in results if r["demonstrated_required"] and len(r["missing_required"] + r["mandatory_status"]["verify"]) >= minimum
                   and (maximum is None or len(r["missing_required"] + r["mandatory_status"]["verify"]) <= maximum)]
        if options:
            choice = max(options, key=lambda r: (r["readiness"], len(r["demonstrated_required"])))
            paths.append({"kind": kind, "role": choice["id"], "name": choice["name"],
                          "demonstrated": [r["matched_option"] for r in choice["evidence"]
                                             if r["skill"] in choice["demonstrated_required"]],
                          "missing": choice["missing_required"]})
    recommendations = results[:5]
    return {"recommendations": recommendations, "best": results[0] if results else None, "roles": results, "paths": paths}


SCORING_VERSION = 4
ROLE_VERSION = hashlib.sha256((DATA / "roles.json").read_bytes()).hexdigest()
_rankings = OrderedDict()
_rank_lock = Lock()


def saved_ranking(owner: str, profile: dict):
    """Bounded process-local cache. The content digest versions legacy profiles too."""
    revision = hashlib.sha256(json.dumps(profile, sort_keys=True).encode()).digest()
    key = (owner, revision, TAXONOMY_VERSION, ROLE_VERSION, SCORING_VERSION)
    with _rank_lock:
        cached = _rankings.get(key)
        if cached is not None:
            _rankings.move_to_end(key)
            return cached
    ranking = role_fit_breakdown(profile)
    with _rank_lock:
        for previous in list(_rankings):
            if previous[0] == owner:
                del _rankings[previous]
        _rankings[key] = ranking
        if len(_rankings) > 32:
            _rankings.popitem(last=False)
    return ranking


def recommend_role(profile: dict, owner: str | None = None) -> dict | None:
    if not profile:
        return None
    ranking = saved_ranking(owner, profile) if owner is not None else role_fit_breakdown(profile)
    best = ranking["best"]
    if not best:
        return None
    return {"id": best["id"], "name": best["name"], "fit": best["fit"], "readiness": best["readiness"]}
