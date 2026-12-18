"""Seeded job discovery, manual imports, fit scoring and the application tracker.

Openings are a curated demo dataset plus any opportunity a student imports.
Sample rows are always labeled as synthetic; nothing is fetched from a network
provider unless an authorised key is configured. "Apply" always opens the
company's own page — PlacementPilot never submits an application.
"""
import json
import time
import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from typing import Annotated

from .. import job_sources, opportunities
from ..catalog import role as role_pack
from ..db import engine
from ..deps import digest, query, student
from ..requirements_parser import normalize_target

router = APIRouter(prefix="/api", tags=["jobs"])
JOBS = {job["id"]: job for job in opportunities.fixture_opportunities()}
STATUSES = [
    "saved", "applied", "screening", "oa", "interview", "offer",
    "accepted", "rejected", "withdrawn", "archived",
]
STATUS_ALIASES = {
    "wishlist": "saved", "interested": "saved", "submitted": "applied",
    "shortlisted": "screening", "assessment": "oa", "online assessment": "oa",
    "interviewing": "interview", "selected": "offer", "hired": "accepted",
    "declined": "rejected", "closed": "archived", "withdrew": "withdrawn",
}
TERMINAL = {"accepted", "rejected", "withdrawn", "archived"}


def normalise_status(value: str | None, default: str = "saved") -> str:
    status = (value or default).strip().casefold()
    status = STATUS_ALIASES.get(status, status)
    if status not in STATUSES:
        raise HTTPException(422, "Unknown application status.")
    return status


def safe_date(value: str | None):
    if not value:
        return None
    text = str(value).strip()
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise HTTPException(422, "Use an ISO date such as 2027-01-31.") from None


def safe_url(value: str | None):
    if not value:
        return None
    if not opportunities.valid_url(value):
        raise HTTPException(422, "Enter a valid http(s) URL or leave it blank.")
    return opportunities.canonical_url(value)


def profile_version(profile: dict) -> str:
    return digest(json.dumps([
        profile.get("raw") or "", profile.get("sections") or {},
        profile.get("column_pages") or [],
    ], sort_keys=True))


def preferences_for(db, owner: str) -> dict:
    row = query(db, "SELECT payload FROM job_preferences WHERE student=:owner", owner=owner).first()
    if not row:
        return opportunities.preference_defaults()
    try:
        return opportunities.normalise_preferences(json.loads(row[0]))
    except (TypeError, ValueError):
        return opportunities.preference_defaults()


def user_rows(db, owner: str):
    return query(
        db,
        "SELECT id,student,payload FROM opportunities WHERE student=:owner",
        owner=owner,
    ).mappings().all()


def lookup_job(db, job_id: str, owner: str | None = None) -> dict:
    if job_id in JOBS:
        return JOBS[job_id]
    if owner:
        row = query(
            db,
            "SELECT payload FROM opportunities WHERE id=:id AND student=:owner",
            id=job_id,
            owner=owner,
        ).first()
        if row:
            payload = json.loads(row[0])
            return opportunities.normalise(
                payload, provider=payload.get("provider") or "manual",
                synthetic=False, owner=owner,
            )
    row = query(db, "SELECT payload FROM imported_jobs WHERE id=:id", id=job_id).first()
    if not row:
        raise HTTPException(404, "Job unavailable.")
    payload = json.loads(row[0])
    return opportunities.normalise(
        payload, provider=payload.get("provider") or "live", synthetic=False,
    )


def live_status(db) -> dict:
    base = job_sources.status()
    last_fetched = query(db, "SELECT MAX(fetched) FROM imported_jobs").scalar()
    last_ts = int(last_fetched) if last_fetched else None
    ttl_seconds = int(base["ttl_hours"]) * 3600
    stale = bool(last_ts and (int(time.time()) - last_ts) > ttl_seconds)
    return {
        **base,
        "last_refreshed": last_ts,
        "stale": stale,
    }


def cached_live(db, owner: str) -> list[dict]:
    ttl_seconds = job_sources.config()["ttl_hours"] * 3600
    now = int(time.time())
    cutoff = now - ttl_seconds
    rows = query(db, "SELECT payload, fetched FROM imported_jobs WHERE fetched >= :cutoff OR id IN "
                     "(SELECT job FROM saved_jobs WHERE student=:owner) ORDER BY fetched DESC",
                 cutoff=cutoff, owner=owner).all()
    items = []
    for row in rows:
        try:
            payload = json.loads(row[0])
        except (TypeError, ValueError):
            continue
        fetched_ts = int(row[1]) if row[1] else None
        norm = opportunities.normalise(
            payload, provider=payload.get("provider") or "live", synthetic=False,
        )
        norm["fetched"] = fetched_ts
        norm["is_stale"] = bool(fetched_ts and (now - fetched_ts) > ttl_seconds)
        items.append(norm)
    return items


class ApplicationSchedule(BaseModel):
    deadline: str | None = None
    interview_date: str | None = None
    assessment_date: str | None = None
    export_id: str | None = Field(default=None, max_length=64)


def save_schedule(db, application_id, owner, body):
    changes = {}
    for field in ("deadline", "interview_date", "assessment_date"):
        if field in body.model_fields_set:
            changes[field] = safe_date(getattr(body, field))
    if "export_id" in body.model_fields_set:
        key = body.export_id or None
        if key and not query(db, "SELECT id FROM approved_exports WHERE id=:id AND student=:owner", id=key, owner=owner).first():
            raise HTTPException(404, "Approved export unavailable.")
        changes["export_id"] = key
    if changes:
        assignments = ", ".join(f"{field}=:{field}" for field in changes)
        query(db, f"UPDATE applications SET {assignments} WHERE id=:id AND student=:owner",
              id=application_id, owner=owner, **changes)


class PersonalApplication(ApplicationSchedule):
    company: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    role: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    apply_url: str | None = Field(default=None, max_length=2000)
    status: str = "saved"
    location: str = Field(default="", max_length=160)
    next_step: str = Field(default="", max_length=400)
    next_date: str | None = Field(default=None, max_length=20)
    resume_ref: str = Field(default="", max_length=200)
    notes: str = Field(default="", max_length=2000)


class ApplicationRequest(ApplicationSchedule):
    job_id: str = Field(max_length=160)
    status: str = "saved"
    notes: str = Field(default="", max_length=2000)
    next_step: str = Field(default="", max_length=400)
    next_date: str | None = Field(default=None, max_length=20)
    resume_ref: str = Field(default="", max_length=200)


class ApplicationUpdate(ApplicationSchedule):
    company: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)] | None = None
    role: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)] | None = None
    status: str | None = None
    notes: str | None = Field(default=None, max_length=2000)
    next_step: str | None = Field(default=None, max_length=400)
    next_date: str | None = Field(default=None, max_length=20)
    resume_ref: str | None = Field(default=None, max_length=200)
    apply_url: str | None = Field(default=None, max_length=2000)


class Preferences(BaseModel):
    locations: list[str] = Field(default_factory=list, max_length=10)
    work_modes: list[str] = Field(default_factory=list, max_length=4)
    employment_types: list[str] = Field(default_factory=list, max_length=5)
    experience_levels: list[str] = Field(default_factory=list, max_length=6)
    preferred_role_id: str = Field(default="", max_length=80)
    include_remote: bool = True
    notes: str = Field(default="", max_length=400)


class ImportPreview(BaseModel):
    description: str = Field(min_length=20, max_length=100000)


class ManualImport(BaseModel):
    company: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=20, max_length=100000)]
    location: str = Field(default="", max_length=160)
    apply_url: str = Field(default="", max_length=2000)
    deadline: str | None = Field(default=None, max_length=20)
    employment_type: str = Field(default="", max_length=40)
    work_mode: str = Field(default="", max_length=40)
    required: list[str] | None = Field(default=None, max_length=40)
    preferred: list[str] | None = Field(default=None, max_length=40)
    source: str = Field(default="Manual import", max_length=120)


def saved_ids(db, owner: str) -> set[str]:
    rows = query(db, "SELECT job FROM saved_jobs WHERE student=:owner", owner=owner).all()
    return {row[0] for row in rows}


def decorate(job: dict, profile: dict, saved: set[str], preferences: dict | None = None,
             role_cache: dict | None = None, today: date | None = None) -> dict:
    preferences = preferences or opportunities.preference_defaults()
    item = opportunities.normalise(
        job, provider=job.get("provider") or ("fixture" if job.get("synthetic") else "manual"),
        synthetic=bool(job.get("synthetic")), owner=job.get("owner"),
        verification=job.get("verification"), today=today,
    )
    return {
        **item,
        "saved": job["id"] in saved,
        "deadline_bucket": opportunities.deadline_bucket(item, today),
        "match": opportunities.recommendation(profile, item, preferences, role_cache),
    }


def source_items(db, owner: str, include_live: bool, saved_only: bool,
                 today: date | None = None) -> list[dict]:
    extras = cached_live(db, owner) if include_live or saved_only else []
    items = [*JOBS.values(), *opportunities.user_opportunities(user_rows(db, owner), today), *extras]
    return items


@router.get("/jobs")
def list_jobs(
    q: str = "",
    role: str = "",
    location: str = "",
    mode: str = "",
    work_mode: str = "",
    employment_type: str = "",
    experience: str = "",
    remote: bool = False,
    remote_scope: str = "",
    min_fit: int = 0,
    min_match: int = 0,
    deadline_days: int = 0,
    saved_only: bool = False,
    mine: bool = False,
    sort: str = "recommend",
    live: bool = False,
    source_kind: str = "",
    include_synthetic: bool = True,
    include_closed: bool = False,
    u=Depends(student),
):
    profile = json.loads(u["profile"])
    today = date.today()
    with engine.connect() as db:
        saved = saved_ids(db, u["id"])
        preferences = preferences_for(db, u["id"])
        source = source_items(db, u["id"], live, saved_only, today)
        live_info = live_status(db)
    kind_filter = source_kind.strip().casefold()
    show_closed = include_closed or saved_only or kind_filter == "expired"
    source = [job for job in source if (not saved_only or job["id"] in saved)
              and (not mine or job["provider"] == "manual")
              and (include_synthetic or not job["synthetic"])
              and (show_closed or opportunities.is_active(job))]
    if kind_filter == "live":
        source = [job for job in source if job.get("live") and not job.get("is_stale")]
    elif kind_filter == "cached":
        source = [job for job in source if job.get("live")]
    elif kind_filter == "sample":
        source = [job for job in source if job.get("synthetic")]
    elif kind_filter == "imported":
        source = [job for job in source if job.get("provider") == "manual"]
    elif kind_filter == "expired":
        source = [job for job in source if not opportunities.is_active(job)]
    source.sort(key=lambda job: (job["id"] not in saved, job["synthetic"]))
    source, duplicates = opportunities.dedupe(source)
    role_cache: dict = {}
    results = []
    for job in source:
        if role and role not in (job.get("role_id"), job.get("role")):
            continue
        if location and not opportunities.location_matches(job.get("location"), location):
            continue
        if mode and mode.casefold() != (job.get("mode") or "").casefold():
            continue
        if work_mode and work_mode.casefold() != (job.get("work_mode") or "").casefold():
            continue
        if employment_type and employment_type.casefold() != (job.get("employment_type") or "").casefold():
            continue
        if experience and experience.casefold() != (job.get("experience") or "").casefold():
            continue
        if remote and job.get("work_mode") != "remote":
            continue
        if remote_scope and (job.get("remote_eligibility") or {}).get("scope") != remote_scope:
            continue
        if deadline_days:
            deadline = job.get("deadline")
            if not deadline:
                continue
            try:
                days = (date.fromisoformat(deadline) - today).days
            except ValueError:
                continue
            if days < 0 or days > deadline_days:
                continue
        if q:
            haystack = " ".join([
                job.get("company") or "", job.get("title") or "", job.get("location") or "",
                job.get("description") or "", *(job.get("skills") or []),
            ]).casefold()
            if q.casefold() not in haystack:
                continue
        item = decorate(job, profile, saved, preferences, role_cache, today)
        if item["match"]["fit"] < min_fit:
            continue
        if item["match"]["score"] < min_match:
            continue
        results.append(item)
    if sort == "new":
        results.sort(key=lambda item: (item.get("posted") or "", item["id"]), reverse=True)
    elif sort == "deadline":
        results.sort(key=lambda item: (item.get("deadline") or "9999-12-31", item["id"]))
    elif sort == "company":
        results.sort(key=lambda item: ((item.get("company") or "").casefold(), item["id"]))
    elif sort == "fit":
        results.sort(key=lambda item: (item["match"]["fit"], item["match"]["score"]), reverse=True)
    else:
        results.sort(key=opportunities.recommendation_order)
    return {
        "total": len(results),
        "live_count": sum(1 for item in results if item.get("live")),
        "synthetic_count": sum(1 for item in results if item.get("synthetic")),
        "imported_count": sum(1 for item in results if item.get("provider") == "manual"),
        "jobs": results,
        "duplicates": duplicates,
        "preferences": preferences,
        "live": live_info,
        "filters": {
            "roles": sorted({(job.get("role_id") or "", job.get("role") or "") for job in source}),
            "locations": sorted({job.get("location") for job in source if job.get("location")}),
            "modes": sorted({job.get("mode") for job in source if job.get("mode")}),
            "work_modes": sorted({job.get("work_mode") for job in source if job.get("work_mode")}),
            "employment_types": sorted({job.get("employment_type") for job in source if job.get("employment_type")}),
            "sources": sorted({job.get("source") for job in source if job.get("source")}),
            "experience": sorted({job.get("experience") for job in source if job.get("experience")}),
        },
    }


@router.get("/jobs/preferences")
def get_preferences(u=Depends(student)):
    with engine.connect() as db:
        return preferences_for(db, u["id"])


@router.put("/jobs/preferences")
def put_preferences(body: Preferences, u=Depends(student)):
    payload = opportunities.normalise_preferences(body.model_dump())
    now = int(time.time())
    with engine.begin() as db:
        query(
            db,
            "INSERT INTO job_preferences (student,payload,updated) VALUES (:owner,:payload,:now) "
            "ON CONFLICT(student) DO UPDATE SET payload=excluded.payload, updated=excluded.updated",
            owner=u["id"], payload=json.dumps(payload), now=now,
        )
    return payload


@router.post("/jobs/import/preview")
def import_preview(body: ImportPreview, u=Depends(student)):
    return opportunities.import_preview(body.description)


@router.post("/jobs/import")
def import_job(body: ManualImport, u=Depends(student)):
    if body.apply_url and not opportunities.valid_url(body.apply_url):
        raise HTTPException(422, "Enter a valid http(s) application URL or leave it blank.")
    if body.deadline:
        try:
            deadline = date.fromisoformat(body.deadline).isoformat()
        except ValueError:
            raise HTTPException(422, "Use an ISO date such as 2027-01-31 for the deadline.") from None
    else:
        deadline = None
    parsed = opportunities.import_preview(body.description)
    required = opportunities._skill_list(body.required if body.required is not None else parsed["required"])
    preferred = opportunities._skill_list(body.preferred if body.preferred is not None else parsed["preferred"])
    payload = {
        "id": "manual-" + str(uuid.uuid4()),
        "company": body.company,
        "title": body.title,
        "role": body.title,
        "description": body.description,
        "location": body.location,
        "apply_url": opportunities.canonical_url(body.apply_url),
        "deadline": deadline,
        "employment_type": body.employment_type,
        "work_mode": body.work_mode,
        "required_skills": required,
        "preferred_skills": preferred,
        "eligibility": parsed["eligibility"],
        "source": body.source or "Manual import",
        "provider": "manual",
        "retrieved": date.today().isoformat(),
    }
    candidate = opportunities.normalise(payload, provider="manual", owner=u["id"])
    now = int(time.time())
    with engine.begin() as db:
        existing = opportunities.user_opportunities(user_rows(db, u["id"]))
        _, duplicates = opportunities.dedupe([*existing, candidate])
        match = next((item for item in duplicates if item["id"] == candidate["id"]), None)
        if match:
            kept = next((job for job in existing if job["id"] == match["kept"]), None)
            if kept:
                return {**kept, "duplicate": True, "duplicates": duplicates}
        query(
            db,
            "INSERT INTO opportunities (id,student,provider,external_id,payload,created,updated) "
            "VALUES (:id,:owner,'manual',:external,:payload,:now,:now)",
            id=payload["id"], owner=u["id"], external=payload["id"],
            payload=json.dumps(payload), now=now,
        )
    profile = json.loads(u["profile"])
    with engine.connect() as db:
        preferences = preferences_for(db, u["id"])
    return {**decorate(candidate, profile, set(), preferences), "duplicate": False,
            "parsed": parsed}


@router.delete("/jobs/{job_id}")
def delete_import(job_id: str, u=Depends(student)):
    with engine.begin() as db:
        result = query(
            db,
            "DELETE FROM opportunities WHERE id=:id AND student=:owner",
            id=job_id, owner=u["id"],
        )
        if result.rowcount != 1:
            raise HTTPException(404, "Only an opportunity you imported can be removed.")
    return {"ok": True}


class RefreshRequest(BaseModel):
    role_id: str = "software-engineer"
    location: str = ""


@router.post("/jobs/refresh")
def refresh_live(body: RefreshRequest, u=Depends(student)):
    if not job_sources.status()["enabled"]:
        raise HTTPException(422, "Live jobs are not configured. Set JOBS_PROVIDER and provider credentials or board token.")
    pack = role_pack(body.role_id)
    if not pack:
        raise HTTPException(404, "Unknown role.")
    cfg = job_sources.config()
    try:
        if len(cfg["providers"]) > 1:
            result = job_sources.fetch_with_status(pack["name"], body.role_id, body.location)
            jobs = result["jobs"]
            providers_ok = result["providers"]
            errors = result["errors"]
        else:
            jobs = job_sources.fetch(pack["name"], body.role_id, body.location)
            providers_ok = cfg["providers"]
            errors = []
    except job_sources.JobProviderError as exc:
        raise HTTPException(exc.status_code, str(exc)) from None
    now = int(time.time())
    with engine.begin() as db:
        for job in jobs:
            query(
                db,
                "INSERT INTO imported_jobs (id,source,payload,fetched) VALUES (:id,:source,:payload,:fetched) "
                "ON CONFLICT(id) DO UPDATE SET payload=excluded.payload, fetched=excluded.fetched",
                id=job["id"],
                source=job["source"],
                payload=json.dumps(job),
                fetched=now,
            )
    return {
        "fetched": len(jobs),
        "jobs": jobs,
        "last_refreshed": now,
        "provider": cfg["provider"],
        "providers": providers_ok,
        "errors": errors,
    }


@router.get("/jobs/{job_id}")
def get_job(job_id: str, u=Depends(student)):
    profile = json.loads(u["profile"])
    with engine.connect() as db:
        job = lookup_job(db, job_id, u["id"])
        saved = saved_ids(db, u["id"])
        preferences = preferences_for(db, u["id"])
    return decorate(job, profile, saved, preferences)


@router.post("/jobs/{job_id}/save")
def toggle_save(job_id: str, u=Depends(student)):
    with engine.begin() as db:
        lookup_job(db, job_id, u["id"])
        existing = query(
            db, "SELECT 1 FROM saved_jobs WHERE student=:owner AND job=:job", owner=u["id"], job=job_id
        ).first()
        if existing:
            query(db, "DELETE FROM saved_jobs WHERE student=:owner AND job=:job", owner=u["id"], job=job_id)
            state = False
        else:
            query(
                db,
                "INSERT INTO saved_jobs (student,job,saved) VALUES (:owner,:job,:saved)",
                owner=u["id"],
                job=job_id,
                saved=int(time.time()),
            )
            state = True
    return {"job": job_id, "saved": state}


@router.post("/jobs/{job_id}/analysis")
def analyze_job(job_id: str, u=Depends(student)):
    """Create a normal target analysis from an opportunity the student can see."""
    profile = json.loads(u["profile"])
    with engine.begin() as db:
        job = lookup_job(db, job_id, u["id"])
        if not profile:
            raise HTTPException(422, "Save your reviewed master résumé first.")
        description = job.get("description") or job.get("title") or ""
        required = job.get("required_skills") or []
        preferred = job.get("preferred_skills") or []
        parsed = opportunities.import_preview(description)
        target = normalize_target({**parsed, "required": required, "preferred": preferred,
                                   "eligibility": job.get("eligibility") or parsed["eligibility"],
                                   "deadlines": list(dict.fromkeys([*parsed["deadlines"], *([job["deadline"]] if job.get("deadline") else [])]))})
        title = f"{job.get('company') or 'Opportunity'} · {job.get('title') or 'Role'}"[:180]
        snapshot = dict(
            title=title, kind="Placement notice", notice=description, target=target,
            profile_version=profile_version(profile), sections=profile["sections"],
            original=profile["raw"], column_pages=profile.get("column_pages", []),
            decisions={}, approved=[], job_id=job_id,
        )
        analysis_id = str(uuid.uuid4())
        query(
            db, "INSERT INTO analyses (id,student,title,snapshot) VALUES (:id,:student,:title,:data)",
            id=analysis_id, student=u["id"], title=title, data=json.dumps(snapshot),
        )
    return {"id": analysis_id, "title": title, "job_id": job_id, "target": target}


def record_event(db, application_id: str, owner: str, status: str,
                 previous: str | None = None, note: str = "") -> None:
    query(
        db,
        "INSERT INTO application_events (id,application,student,status,previous,note,created) "
        "VALUES (:id,:application,:owner,:status,:previous,:note,:created)",
        id=str(uuid.uuid4()), application=application_id, owner=owner,
        status=status, previous=previous, note=note[:2000], created=int(time.time()),
    )


def event_rows(db, application_id: str, owner: str) -> list[dict]:
    rows = query(
        db,
        "SELECT status,previous,note,created FROM application_events "
        "WHERE application=:id AND student=:owner ORDER BY created ASC",
        id=application_id, owner=owner,
    ).mappings().all()
    return [dict(row) for row in rows]


def apply_row(row, events: list[dict] | None = None) -> dict:
    data = dict(row)
    job = JOBS.get(data["job"])
    data["apply_url"] = data.get("apply_url") or (job["apply_url"] if job else None)
    stored = data.pop("skill_list", None)
    data["skills"] = json.loads(stored) if stored else (job["skills"] if job else [])
    data["status"] = normalise_status(data.get("status"), "saved") if data.get("status") else "saved"
    data["next_step"] = data.get("next_step") or ""
    data["next_date"] = data.get("next_date") or None
    data["resume_ref"] = data.get("resume_ref") or ""
    data["archived"] = data["status"] == "archived"
    if events is not None:
        data["history"] = events
    return data


def scheduled_events(items, today):
    upcoming = []
    for item in items:
        if item["status"] in TERMINAL:
            continue
        for field, label in (("deadline", "Application deadline"), ("assessment_date", "Assessment"),
                             ("interview_date", "Interview"), ("next_date", item.get("next_step") or "Next step")):
            if item.get(field):
                try:
                    scheduled = date.fromisoformat(item[field])
                except ValueError:
                    continue
                upcoming.append({"id": item["id"], "company": item["company"], "role": item["role"],
                                 "status": item["status"], "field": field, "next_step": label, "next_date": scheduled.isoformat(),
                                 "days": (scheduled - today).days})
    return sorted(upcoming, key=lambda item: item["next_date"])


@router.get("/tracker")
def tracker(
    q: str = "",
    status: str = "",
    sort: str = "updated",
    include_archived: bool = True,
    u=Depends(student),
):
    with engine.connect() as db:
        rows = query(
            db,
            "SELECT * FROM applications WHERE student=:owner",
            owner=u["id"],
        ).mappings().all()
        event_rows_all = query(
            db,
            "SELECT application,status,previous,note,created FROM application_events "
            "WHERE student=:owner ORDER BY created ASC",
            owner=u["id"],
        ).mappings().all()
    history: dict[str, list[dict]] = {}
    for event in event_rows_all:
        history.setdefault(event["application"], []).append(dict(event))
    items = [apply_row(row, history.get(row["id"], [])) for row in rows]
    if q:
        needle = q.casefold()
        items = [item for item in items if needle in " ".join([
            item.get("company") or "", item.get("role") or "", item.get("notes") or "",
            item.get("next_step") or "", item.get("resume_ref") or "",
        ]).casefold()]
    wanted = normalise_status(status, "") if status else ""
    if wanted:
        items = [item for item in items if item["status"] == wanted]
    if not include_archived:
        items = [item for item in items if item["status"] != "archived"]
    order = {name: index for index, name in enumerate(STATUSES)}
    if sort == "deadline":
        items.sort(key=lambda item: (item.get("deadline") or item.get("next_date") or "9999-12-31", item.get("company") or ""))
    elif sort == "company":
        items.sort(key=lambda item: ((item.get("company") or "").casefold(), item.get("role") or ""))
    elif sort == "status":
        items.sort(key=lambda item: (order.get(item["status"], 99), -(item.get("updated") or 0)))
    elif sort == "applied":
        items.sort(key=lambda item: (item.get("applied") or 0), reverse=True)
    else:
        items.sort(key=lambda item: (item.get("updated") or 0), reverse=True)
    counts = {name: 0 for name in STATUSES}
    for item in items:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    today = date.today()
    upcoming = scheduled_events(items, today)
    metrics = {
        "total": len(items),
        "active": sum(1 for item in items if item["status"] not in TERMINAL),
        "offers": sum(1 for item in items if item["status"] in {"offer", "accepted"}),
        "interviews": sum(1 for item in items if item["status"] == "interview"),
        "upcoming_7d": sum(1 for item in upcoming if 0 <= item["days"] <= 7),
        "upcoming_30d": sum(1 for item in upcoming if 0 <= item["days"] <= 30),
        "overdue": sum(1 for item in upcoming if item["days"] < 0),
    }
    return {
        "items": items, "counts": counts, "statuses": STATUSES, "total": len(items),
        "upcoming": upcoming, "metrics": metrics,
        "filters": {"sort": sort, "query": q, "status": wanted, "include_archived": include_archived},
    }


@router.get("/tracker/{application_id}")
def tracker_detail(application_id: str, u=Depends(student)):
    with engine.connect() as db:
        row = query(
            db,
            "SELECT * FROM applications WHERE id=:id AND student=:owner",
            id=application_id, owner=u["id"],
        ).mappings().first()
        if not row:
            raise HTTPException(404, "Application unavailable.")
        events = event_rows(db, application_id, u["id"])
    if not events:
        events = [{
            "status": row["status"], "previous": None,
            "note": "History began after this record was created.",
            "created": row["applied"] or row["updated"],
        }]
    return apply_row(row, events)


@router.post("/tracker")
def add_application(body: ApplicationRequest, u=Depends(student)):
    status = normalise_status(body.status)
    next_date = safe_date(body.next_date)
    now = int(time.time())
    with engine.begin() as db:
        job = lookup_job(db, body.job_id, u["id"])
        existing = query(
            db,
            "SELECT * FROM applications WHERE student=:owner AND job=:job",
            owner=u["id"],
            job=body.job_id,
        ).mappings().first()
        if existing:
            application_id = existing["id"]
        else:
            application_id = str(uuid.uuid4())
            query(
                db,
                "INSERT INTO applications (id,student,job,company,role,location,status,applied,updated,notes,apply_url,skill_list,next_step,next_date,resume_ref) "
                "VALUES (:id,:owner,:job,:company,:role,:location,:status,:applied,:updated,:notes,:url,:skills,:next_step,:next_date,:resume_ref)",
                id=application_id,
                owner=u["id"],
                job=job["id"],
                url=job["apply_url"],
                skills=json.dumps(job["skills"]),
                company=job["company"],
                role=job["role"],
                location=job["location"],
                status=status,
                applied=now if status != "saved" else None,
                updated=now,
                notes=body.notes,
                next_step=body.next_step,
                next_date=next_date,
                resume_ref=body.resume_ref,
            )
            if "deadline" not in body.model_fields_set and job.get("deadline"):
                body = body.model_copy(update={"deadline":job["deadline"]})
            save_schedule(db, application_id, u["id"], body)
            record_event(db, application_id, u["id"], status, None, "Application created.")
        row = query(
            db,
            "SELECT * FROM applications WHERE id=:id AND student=:owner",
            id=application_id,
            owner=u["id"],
        ).mappings().first()
        events = event_rows(db, application_id, u["id"])
    return apply_row(row, events)


@router.post("/tracker/personal")
def add_personal(body: PersonalApplication, u=Depends(student)):
    application_id = str(uuid.uuid4())
    now = int(time.time())
    status = normalise_status(body.status)
    next_date = safe_date(body.next_date)
    url = safe_url(body.apply_url)
    with engine.begin() as db:
        query(db, "INSERT INTO applications (id,student,job,company,role,location,status,applied,updated,apply_url,notes,next_step,next_date,resume_ref) "
                  "VALUES (:id,:owner,:job,:company,:role,:location,:status,:applied,:now,:url,:notes,:next_step,:next_date,:resume_ref)",
              id=application_id, owner=u["id"], job="personal-" + application_id,
              company=body.company, role=body.role, location=body.location, status=status,
              applied=None if status == "saved" else now, now=now, url=url,
              notes=body.notes, next_step=body.next_step, next_date=next_date,
              resume_ref=body.resume_ref)
        save_schedule(db, application_id, u["id"], body)
        record_event(db, application_id, u["id"], status, None, "Personal application created.")
        row = query(
            db, "SELECT * FROM applications WHERE id=:id AND student=:owner",
            id=application_id, owner=u["id"],
        ).mappings().first()
        events = event_rows(db, application_id, u["id"])
    return apply_row(row, events)


@router.patch("/tracker/{application_id}")
def update_application(application_id: str, body: ApplicationUpdate, u=Depends(student)):
    with engine.begin() as db:
        row = query(
            db,
            "SELECT * FROM applications WHERE id=:id AND student=:owner",
            id=application_id,
            owner=u["id"],
        ).mappings().first()
        if not row:
            raise HTTPException(404, "Application unavailable.")
        status = normalise_status(body.status) if body.status is not None else normalise_status(row["status"])
        notes = row["notes"] if body.notes is None else body.notes
        next_step = row["next_step"] if body.next_step is None else body.next_step
        next_date = row["next_date"] if body.next_date is None else safe_date(body.next_date)
        resume_ref = row["resume_ref"] if body.resume_ref is None else body.resume_ref
        apply_url = row["apply_url"] if body.apply_url is None else safe_url(body.apply_url)
        now = int(time.time())
        query(
            db,
            "UPDATE applications SET company=COALESCE(:company,company),role=COALESCE(:role,role),status=:status,notes=:notes,next_step=:next_step,"
            "next_date=:next_date,resume_ref=:resume_ref,apply_url=:apply_url,updated=:updated,"
            "applied=CASE WHEN :status <> 'saved' AND applied IS NULL THEN :updated ELSE applied END "
            "WHERE id=:id AND student=:owner",
            status=status, company=body.company, role=body.role,
            notes=notes,
            next_step=next_step,
            next_date=next_date,
            resume_ref=resume_ref,
            apply_url=apply_url,
            updated=now,
            id=application_id,
            owner=u["id"],
        )
        save_schedule(db, application_id, u["id"], body)
        if status != normalise_status(row["status"]):
            record_event(db, application_id, u["id"], status, normalise_status(row["status"]),
                         body.notes or "")
        updated = query(
            db,
            "SELECT * FROM applications WHERE id=:id AND student=:owner",
            id=application_id,
            owner=u["id"],
        ).mappings().first()
        events = event_rows(db, application_id, u["id"])
    return apply_row(updated, events)


@router.delete("/tracker/{application_id}")
def delete_application(application_id: str, u=Depends(student)):
    with engine.begin() as db:
        query(
            db,
            "DELETE FROM application_events WHERE application=:id AND student=:owner",
            id=application_id, owner=u["id"],
        )
        result = query(
            db,
            "DELETE FROM applications WHERE id=:id AND student=:owner",
            id=application_id,
            owner=u["id"],
        )
        if result.rowcount != 1:
            raise HTTPException(404, "Application unavailable.")
    return {"ok": True}
