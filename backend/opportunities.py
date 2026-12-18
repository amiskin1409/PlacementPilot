"""Provider-independent opportunity model and deterministic recommendations.

Phase 8 keeps the existing curated jobs dataset and live provider hook, but adds
one normalised shape for every source: the demo fixture, a student's manual
import and (in future) a licensed live provider.  Nothing here performs network
access.  Manual imports are user-scoped; the fixture is clearly marked as
synthetic sample data.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import date, datetime, timedelta
from urllib.parse import urlsplit, urlunsplit

from . import match
from .catalog import canonical, jobs as fixture_jobs, resources as resource_catalog, role as role_pack

EMPLOYMENT_TYPES = ("internship", "graduate", "fresher", "entry-level", "full-time", "part-time", "contract", "unknown")
WORK_MODES = ("remote", "hybrid", "onsite", "unknown")
LISTING_STATUSES = ("open", "closed", "expired", "withdrawn", "unknown")
VERIFICATIONS = ("synthetic", "user-imported", "provider")

EMPLOYMENT_LABELS = {
    "internship": "Internship",
    "graduate": "Graduate",
    "fresher": "Fresher",
    "entry-level": "Entry level",
    "full-time": "Full time",
    "part-time": "Part time",
    "contract": "Contract",
    "unknown": "Not specified",
}

LOCATION_ALIASES = {
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "bengaluru": "Bengaluru",
    "bombay": "Mumbai",
    "madras": "Chennai",
    "calcutta": "Kolkata",
    "gurgaon": "Gurugram",
    "mysore": "Mysuru",
    "mangalore": "Mangaluru",
    "cochin": "Kochi",
    "new delhi": "Delhi",
    "delhi ncr": "Delhi",
    "ncr": "Delhi",
}
_LOCATION_ALIAS_RE = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in sorted(LOCATION_ALIASES, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

_INDIA_REMOTE_RE = re.compile(
    r"\b(?:india|pan[- ]india|anywhere in india|bengaluru|mumbai|delhi|hyderabad|pune|chennai|kolkata|gurugram|noida|kochi|mysuru|mangaluru)\b",
    re.IGNORECASE,
)
_NON_INDIA_REMOTE_RE = re.compile(
    r"\b(?:us only|usa only|united states only|north america only|emea only|eu only|uk only|canada only|australia only|u\.s\. work authorization|us work authorization|must be located in the us)\b",
    re.IGNORECASE,
)
WORK_MODE_LABELS = {
    "remote": "Remote",
    "hybrid": "Hybrid",
    "onsite": "On-site",
    "unknown": "Not specified",
}

DEFAULT_PREFERENCES = {
    "locations": [],
    "work_modes": [],
    "employment_types": [],
    "experience_levels": [],
    "preferred_role_id": "",
    "include_remote": True,
    "notes": "",
}


def _text(value, limit: int = 4000) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def canonical_url(url: str) -> str:
    """Return a stable http(s) URL or an empty string for anything invalid."""
    raw = (url or "").strip()
    if not raw:
        return ""
    try:
        if any(c.isspace() or ord(c) < 32 or c == chr(92) for c in raw):
            return ""
        parts = urlsplit(raw)
        if parts.username is not None or parts.password is not None or not parts.hostname:
            return ""
        _ = parts.port
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return ""
    host = parts.netloc.casefold()
    if not host or "." not in host:
        return ""
    path = parts.path.rstrip("/") or "/"
    query = "&".join(field for field in parts.query.split("&")
                     if field and not field.partition("=")[0].casefold().startswith("utm_"))
    return urlunsplit((parts.scheme.lower(), host, path, query, parts.fragment))


def valid_url(url: str) -> bool:
    return bool(canonical_url(url))


def _iso_date(value) -> str | None:
    if not value:
        return None
    if isinstance(value, (date, datetime)):
        return value.isoformat()[:10]
    text = str(value).strip()[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return None
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return None


def normalize_location(value: str | None) -> str:
    """Normalize common India city aliases (e.g. Bangalore -> Bengaluru)."""
    cleaned = _text(value, 160)
    if not cleaned or cleaned.casefold() == "not specified":
        return "Not specified"
    return _LOCATION_ALIAS_RE.sub(lambda m: LOCATION_ALIASES[m.group(1).casefold()], cleaned)


def location_matches(job_location: str | None, wanted_location: str | None) -> bool:
    """Case-insensitive, alias-aware location check (Bengaluru <-> Bangalore)."""
    wanted = normalize_location(wanted_location)
    if not wanted or wanted == "Not specified":
        return True
    actual = normalize_location(job_location)
    if not actual or actual == "Not specified":
        return False
    return wanted.casefold() in actual.casefold()


def remote_eligibility(raw: dict, location: str, description: str, work_mode: str) -> dict:
    """Determine India-specific remote eligibility without fabricating claims."""
    if work_mode != "remote":
        return {
            "scope": "not_applicable",
            "india_eligible": None,
            "label": "Not a remote role",
        }
    explicit = raw.get("remote_eligibility")
    if isinstance(explicit, dict) and explicit.get("scope") in ("india", "restricted", "unknown", "global"):
        return explicit
    haystack = f"{location} {description[:1200]}"
    if _NON_INDIA_REMOTE_RE.search(haystack):
        return {
            "scope": "restricted",
            "india_eligible": False,
            "label": "Remote (non-India restriction stated)",
        }
    if _INDIA_REMOTE_RE.search(location) or re.search(
            r"\b(?:remote (?:in|from)|work (?:in|from)|based in|anywhere in|residents of) india\b",
            description, re.I):
        return {
            "scope": "india",
            "india_eligible": True,
            "label": "Remote (India eligible)",
        }
    return {
        "scope": "unknown",
        "india_eligible": None,
        "label": "Remote (country eligibility not stated)",
    }


def is_active(job: dict) -> bool:
    """Return False when a listing is confirmed closed, expired, or withdrawn."""
    return (job.get("status") or "unknown").casefold() not in ("closed", "expired", "withdrawn")


def _employment_type(raw: dict) -> str:
    explicit = _text(raw.get("employment_type"), 40).casefold().replace("_", " ").replace("-", " ")
    if explicit:
        if "intern" in explicit:
            return "internship"
        if explicit in {"graduate", "new grad", "graduate trainee"}:
            return "graduate"
        if explicit == "fresher":
            return "fresher"
        if explicit in {"entry", "entry level", "junior"}:
            return "entry-level"
        if "part" in explicit:
            return "part-time"
        if "contract" in explicit or "temporary" in explicit:
            return "contract"
        if "full" in explicit:
            return "full-time"
    title_text = " ".join(_text(raw.get(key), 200) for key in ("role", "title")).casefold()
    haystack = " ".join(
        _text(raw.get(key), 200) for key in ("role", "title", "experience", "description")
    ).casefold()
    for text in (title_text, haystack):
        if re.search(r"\bintern(?:ship|s)?\b", text):
            return "internship"
        if re.search(r"\bgraduate\s+(?:software\s+)?(?:engineer|program|role|trainee|developer|analyst)\b|\bnew\s+grad\b", text):
            return "graduate"
        if re.search(r"\bfresher(?:s)?\b", text):
            return "fresher"
        if re.search(r"\bentry[ -]level\b", text):
            return "entry-level"
    years = re.search(r"\b(0\s*[-–]\s*1|0\s*[-–]\s*2|0\s*to\s*1)\s*(?:\+)?\s*years?", haystack)
    if years:
        return "fresher" if years.group(1).replace(" ", "").startswith("0–1") or "to" in years.group(1) else "entry-level"
    return "unknown"


def _work_mode(raw: dict) -> str:
    explicit = _text(raw.get("work_mode") or raw.get("mode"), 40).casefold().replace("_", " ")
    if explicit:
        if "remote" in explicit or "work from home" in explicit or explicit == "wfh":
            return "remote"
        if "hybrid" in explicit:
            return "hybrid"
        if "on" in explicit and "site" in explicit:
            return "onsite"
    haystack = _text(raw.get("location"), 200).casefold()
    if "remote" in haystack:
        return "remote"
    if "hybrid" in haystack:
        return "hybrid"
    return "unknown"


def _skill_list(values, limit: int = 40) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values or []:
        name = canonical(_text(value, 120))
        if not name:
            continue
        key = name.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(name)
        if len(out) >= limit:
            break
    return out


def normalise(raw: dict, *, provider: str, synthetic: bool = False, owner: str | None = None,
              verification: str | None = None, today: date | None = None) -> dict:
    """Return one opportunity in the stable public/private shape.

    The legacy keys ``role``, ``mode``, ``skills``, ``salary`` and ``posted`` are
    preserved so the Phase 4 matcher, dashboard and compiled client keep working.
    """
    raw = dict(raw or {})
    today = today or date.today()
    title = _text(raw.get("title") or raw.get("role"), 160)
    company = _text(raw.get("company"), 160)
    location = normalize_location(raw.get("location"))
    description = str(raw.get("description") or "").strip()[:100000]
    apply_url = canonical_url(raw.get("apply_url") or "")
    deadline = _iso_date(raw.get("deadline"))
    employment_type = _employment_type({**raw, "role": title})
    work_mode = _work_mode({**raw, "location": location})
    remote_elig = remote_eligibility(raw, location, description, work_mode)
    required = _skill_list(raw.get("required_skills") or raw.get("required") or [])
    preferred = _skill_list(raw.get("preferred_skills") or raw.get("preferred") or [])
    fallback = _skill_list(raw.get("skills") or [])
    if provider not in {"manual", "fixture"} and "required_skills" not in raw and description:
        parsed = import_preview(description)
        required, preferred = _skill_list(parsed["required"]), _skill_list(parsed["preferred"])
    elif not required and not preferred and "required_skills" not in raw:
        required = fallback
    skills = _skill_list([*required, *preferred, *fallback])
    external_id = _text(raw.get("external_id") or raw.get("id"), 120)
    opportunity_id = _text(raw.get("id"), 120) or (
        "manual-" + str(uuid.uuid4()) if provider == "manual" else
        f"{provider}-{external_id or uuid.uuid4().hex}"
    )
    if owner and provider == "manual" and not opportunity_id.startswith("manual-"):
        opportunity_id = "manual-" + opportunity_id
    status = _text(raw.get("status"), 20).casefold()
    if status not in LISTING_STATUSES:
        status = "expired" if deadline and date.fromisoformat(deadline) < today else "unknown"
    if deadline and date.fromisoformat(deadline) < today and status in ("open", "unknown"):
        status = "expired"
    label = verification or ("synthetic" if synthetic else "user-imported" if owner else "provider")
    if label not in VERIFICATIONS:
        label = "provider"
    retrieved = _iso_date(raw.get("retrieved")) or today.isoformat()
    role_id = _text(raw.get("role_id"), 80)
    if not role_id or not role_pack(role_id):
        matched_role = role_pack(title)
        role_id = matched_role["id"] if matched_role else ""
    return {
        "id": opportunity_id,
        "external_id": external_id,
        "provider": provider,
        "title": title,
        "role": title,
        "company": company,
        "location": location,
        "employment_type": employment_type,
        "employment_label": EMPLOYMENT_LABELS[employment_type],
        "work_mode": work_mode,
        "remote_eligibility": remote_elig,
        "mode": WORK_MODE_LABELS[work_mode] if work_mode != "unknown" else _text(raw.get("mode"), 40) or "Not specified",
        "experience": _text(raw.get("experience"), 120) or "Not specified",
        "education": _text(raw.get("education"), 200) or "Not specified",
        "required_skills": required,
        "preferred_skills": preferred,
        "skills": skills,
        "description": description,
        "eligibility": raw.get("eligibility") or [],
        "deadline": deadline,
        "apply_url": apply_url,
        "source": _text(raw.get("source"), 120) or ("Sample data" if synthetic else "Manual import"),
        "retrieved": retrieved,
        "verified": bool(raw.get("verified")) if label == "provider" else False,
        "verification": label,
        "status": status,
        "synthetic": bool(synthetic),
        "owner": owner,
        "role_id": role_id,
        "salary": _text(raw.get("salary"), 80) or "Not disclosed",
        "posted": _iso_date(raw.get("posted")) or "",
        "live": provider not in ("fixture", "manual"),
    }


def fixture_opportunities(today: date | None = None) -> list[dict]:
    return [
        normalise(job, provider="fixture", synthetic=True, today=today)
        for job in fixture_jobs()
    ]


def user_opportunities(rows, today: date | None = None) -> list[dict]:
    """Turn stored ``opportunities`` rows into normalised opportunities."""
    items = []
    for row in rows:
        try:
            payload = json.loads(row["payload"])
        except (TypeError, ValueError, KeyError):
            continue
        items.append(normalise(
            payload, provider=payload.get("provider") or "manual",
            synthetic=False, owner=row.get("student"), today=today,
        ))
    return items


def dedupe(items: list[dict]) -> tuple[list[dict], list[dict]]:
    """Drop exact duplicates without merging genuinely distinct vacancies.

    Two records are the same opportunity only when provider+external id match,
    the canonical apply URL matches, or title+company+location match *and* the
    employment type and deadline agree.  Every merge is reported.
    """
    unique: list[dict] = []
    seen_ids: dict[tuple[str, str], str] = {}
    seen_urls: dict[str, str] = {}
    seen_keys: dict[tuple[str, str, str, str, str], tuple[str, str, str]] = {}
    duplicates: list[dict] = []
    for job in items:
        provider = (job.get("provider") or "").casefold()
        external = (job.get("external_id") or "").casefold()
        url = canonical_url(job.get("apply_url") or "")
        key = (
            _text(job.get("title"), 160).casefold(),
            _text(job.get("company"), 160).casefold(),
            normalize_location(job.get("location")).casefold(),
            job.get("employment_type") or "unknown",
            job.get("deadline") or "",
        )
        kept = None
        reason = ""
        if provider and external and (provider, external) in seen_ids:
            kept = seen_ids[(provider, external)]
            reason = "provider identifier"
        elif url and url in seen_urls:
            kept = seen_urls[url]
            reason = "canonical application URL"
        elif all(key[:3]) and key in seen_keys:
            prev_id, prev_provider, prev_external = seen_keys[key]
            # Live providers with distinct requisition IDs represent separate openings.
            distinct_requisition = (
                provider not in ("", "fixture", "manual")
                and bool(external)
                and prev_provider == provider
                and bool(prev_external)
                and prev_external != external
            )
            if not distinct_requisition:
                kept = prev_id
                reason = "normalised title, company, location and type"
        if kept:
            duplicates.append({"id": job.get("id"), "kept": kept, "reason": reason})
            continue
        unique.append(job)
        if provider and external:
            seen_ids[(provider, external)] = job["id"]
        if url:
            seen_urls[url] = job["id"]
        if all(key[:3]) and key not in seen_keys:
            seen_keys[key] = (job["id"], provider, external)
    return unique, duplicates


def preference_defaults() -> dict:
    return {
        **DEFAULT_PREFERENCES,
        "locations": list(DEFAULT_PREFERENCES["locations"]),
        "work_modes": [],
        "employment_types": [],
        "experience_levels": [],
    }


def normalise_preferences(payload: dict | None) -> dict:
    payload = payload or {}
    locations = []
    for value in payload.get("locations") or []:
        name = normalize_location(value)[:80]
        if name and name != "Not specified" and name.casefold() not in {item.casefold() for item in locations}:
            locations.append(name)
    modes = []
    for value in payload.get("work_modes") or []:
        mode = _text(value, 40).casefold()
        if mode in WORK_MODES and mode != "unknown" and mode not in modes:
            modes.append(mode)
    kinds = []
    for value in payload.get("employment_types") or []:
        kind = _text(value, 40).casefold()
        if kind in EMPLOYMENT_TYPES and kind != "unknown" and kind not in kinds:
            kinds.append(kind)
    exp_levels = []
    for value in payload.get("experience_levels") or []:
        exp = _text(value, 40)
        if exp and exp.casefold() not in {item.casefold() for item in exp_levels}:
            exp_levels.append(exp)
    role_id = _text(payload.get("preferred_role_id"), 80)
    pack = role_pack(role_id) if role_id else None
    return {
        "locations": locations[:10],
        "work_modes": modes[:4],
        "employment_types": kinds[:5],
        "experience_levels": exp_levels[:6],
        "preferred_role_id": pack["id"] if pack else "",
        "include_remote": bool(payload.get("include_remote", True)),
        "notes": _text(payload.get("notes"), 400),
    }


def _location_match(job: dict, preferences: dict) -> str:
    if job.get("work_mode") == "remote" and preferences.get("include_remote", True):
        remote_elig = job.get("remote_eligibility") or {}
        if remote_elig.get("scope") == "restricted":
            return "mismatch"
        return "match"
    locations = preferences.get("locations") or []
    if not locations:
        return "unknown"
    haystack = normalize_location(job.get("location"))
    if not haystack or haystack == "Not specified":
        return "unknown"
    if any(location_matches(haystack, name) for name in locations):
        return "match"
    return "mismatch"


def _employment_match(job: dict, preferences: dict) -> str:
    wanted = preferences.get("employment_types") or []
    if not wanted:
        return "unknown"
    kind = job.get("employment_type") or "unknown"
    if kind == "unknown":
        return "unknown"
    return "match" if kind in wanted else "mismatch"


def eligibility_view(job: dict, sections: dict | None = None) -> dict:
    """Conservative eligibility summary.

    A listing without an explicit, checkable rule is reported as unknown rather
    than incompatible.  The reviewed résumé is used only for explicit clauses.
    """
    from .eligibility import evaluate_condition

    conditions = job.get("eligibility") or []
    if isinstance(conditions, str):
        conditions = [conditions]
    results = []
    for clause in conditions:
        status, reason = evaluate_condition(clause, sections or {})
        results.append({"condition": clause, "status": status, "reason": reason})
    if not results:
        return {"status": "unknown", "reasons": [
            "The listing does not state a checkable eligibility rule. Confirm with the employer."
        ], "conditions": []}
    decisive = {row["status"] for row in results}
    status = "fails" if "Does not meet requirement" in decisive else (
        "check" if "Requires verification" in decisive else "meets" if decisive == {"Meets requirement"} else "unknown"
    )
    return {"status": status, "reasons": [row["reason"] for row in results], "conditions": results}


def recommended_prep(
    missing_required: list[str],
    partial_required: list[str],
    missing_preferred: list[str],
    limit: int = 4,
) -> list[dict]:
    """Recommend preparation activities from the curated resource catalog for gap skills."""
    resources = resource_catalog()
    activities: list[dict] = []
    seen_skills: set[str] = set()
    candidates = [
        *((skill, "Missing required skill") for skill in missing_required),
        *((skill, "Verify proficiency in project/interview") for skill in partial_required),
        *((skill, "Missing preferred skill") for skill in missing_preferred),
    ]
    for skill, reason in candidates:
        key = skill.casefold()
        if key in seen_skills:
            continue
        seen_skills.add(key)
        entries = resources.get(skill) or []
        if entries:
            top = entries[0]
            activities.append({
                "skill": skill,
                "reason": reason,
                "title": top.get("title") or f"Practice {skill}",
                "platform": top.get("platform") or "PlacementPilot",
                "url": top.get("url") or "",
                "type": top.get("type") or "guide",
                "hours": top.get("hours") or 4,
            })
        else:
            activities.append({
                "skill": skill,
                "reason": reason,
                "title": f"Build & verify {skill} in a project",
                "platform": "PlacementPilot Prepare",
                "url": "",
                "type": "practice",
                "hours": 4,
            })
        if len(activities) >= limit:
            break
    return activities


def recommendation(profile: dict, job: dict, preferences: dict | None = None,
                   role_cache: dict | None = None) -> dict:
    """Explain suitability without claiming a hiring probability.

    Score = 50% required-skill alignment + 20% preferred-skill alignment
            + 20% evidence-based role readiness + 10% career relevance.

    Missing job details stay ``unknown`` and never count as a mismatch.  The
    formula is deliberately separate from ATS and résumé readiness.
    """
    preferences = normalise_preferences(preferences) if preferences is not None else preference_defaults()
    required = job.get("required_skills", job.get("skills")) or []
    preferred = job.get("preferred_skills") or []
    snapshot = match.profile_snapshot(profile)
    sections = snapshot.get("sections", {})
    if required:
        req_rows = match.skill_rows(snapshot, required)
        required_alignment = round(100 * sum(1 for row in req_rows if row["present"]) / len(req_rows), 1)
        missing_required = [row["skill"] for row in req_rows if row["primary_state"] == "missing"]
        partial_required = [row["skill"] for row in req_rows if row["primary_state"] == "verify"]
    else:
        required_alignment = None
        missing_required, partial_required = [], []
    if preferred:
        pref_rows = match.skill_rows(snapshot, preferred)
        preferred_alignment = round(100 * sum(1 for row in pref_rows if row["present"]) / len(pref_rows), 1)
        missing_preferred = [row["skill"] for row in pref_rows if row["primary_state"] == "missing"]
    else:
        preferred_alignment = None
        missing_preferred = []
    role_cache = {} if role_cache is None else role_cache
    role_id = job.get("role_id") or ""
    readiness = None
    career_relevance = None
    if role_id and role_pack(role_id):
        if role_id not in role_cache:
            role_cache[role_id] = match.role_fit(profile, role_id)
        role_data = role_cache[role_id]
        readiness = role_data["readiness"]
        career_relevance = role_data.get("role_fit", role_data.get("fit"))
    components = {
        "required": required_alignment,
        "preferred": preferred_alignment,
        "readiness": readiness,
        "career": career_relevance,
    }
    weights = {"required": 0.5, "preferred": 0.2, "readiness": 0.2, "career": 0.1}
    present = {key: value for key, value in components.items() if value is not None}
    if present:
        total_weight = sum(weights[key] for key in present)
        score = round(sum(value * weights[key] for key, value in present.items()) / total_weight, 1)
    else:
        score = 0.0
    fit = match.job_fit(profile, {**job, "skills": job.get("skills") or required + preferred})
    parts_text = []
    if required_alignment is not None:
        parts_text.append(f"Required skills {required_alignment}% (weight 50%)")
    if preferred_alignment is not None:
        parts_text.append(f"Preferred skills {preferred_alignment}% (weight 20%)")
    if readiness is not None:
        parts_text.append(f"Role readiness {readiness}% (weight 20%)")
    if career_relevance is not None:
        parts_text.append(f"Career relevance {career_relevance}% (weight 10%)")
    explanation = {
        "formula": "50% required skills + 20% preferred skills + 20% role readiness + 10% career relevance (re-weighted over stated components)",
        "summary": " · ".join(parts_text) if parts_text else "No stated skill requirements to score.",
    }
    prep_activities = recommended_prep(missing_required, partial_required, missing_preferred)
    return {
        "score": score,
        "fit": fit["fit"],
        "required_alignment": required_alignment,
        "preferred_alignment": preferred_alignment,
        "readiness": readiness,
        "career_relevance": career_relevance,
        "components": components,
        "weights": weights,
        "explanation": explanation,
        "matched": fit["matched"],
        "partial": fit["partial"],
        "missing": fit["missing"],
        "missing_required": missing_required,
        "partial_required": partial_required,
        "missing_preferred": missing_preferred,
        "prep_activities": prep_activities,
        "eligibility": eligibility_view(job, sections),
        "remote_eligibility": job.get("remote_eligibility") or {"scope": "unknown", "india_eligible": None, "label": "Remote (country eligibility not stated)"},
        "location_match": _location_match(job, preferences),
        "employment_match": _employment_match(job, preferences),
        "reasons": [
            reason for reason in fit["reasons"] if reason
        ] + [
            "Suitability is an evidence-based estimate, not a probability of being hired.",
        ],
    }


def recommendation_order(job: dict) -> tuple:
    match_data = job.get("match") or {}
    return (
        -float(match_data.get("score") or 0),
        -(int(match_data.get("fit") or 0)),
        job.get("deadline") or "9999-12-31",
        job.get("company") or "",
        job.get("title") or "",
    )


def deadline_bucket(job: dict, today: date | None = None) -> str | None:
    deadline = _iso_date(job.get("deadline"))
    if not deadline:
        return None
    today = today or date.today()
    days = (date.fromisoformat(deadline) - today).days
    if days < 0:
        return "closed"
    if days <= 7:
        return "this week"
    if days <= 30:
        return "this month"
    return "later"


def import_preview(description: str) -> dict:
    """Parse a pasted description with the existing Phase 4 requirement parser."""
    from .requirements_parser import parse_target

    parsed = parse_target(description)
    return {
        "required": parsed.get("required", []),
        "preferred": parsed.get("preferred", []),
        "responsibilities": parsed.get("responsibilities", []),
        "eligibility": parsed.get("eligibility", []),
        "deadlines": parsed.get("deadlines", []),
        "review": parsed.get("review", []),
    }


def sample_notice() -> str:
    return (
        "Role: Backend Engineering Intern\n"
        "Company: Sample Analytics Pvt. Ltd.\n"
        "Location: Remote\n"
        "Required: Python, SQL, REST APIs, Git\n"
        "Preferred: Docker, PostgreSQL\n"
        "This is a synthetic sample opportunity used only for demonstration.\n"
    )
