"""Seeded job discovery, fit scoring and an application tracker.

Openings are a curated demo dataset. "Apply" always opens the company's own
career page; PlacementPilot never submits an application on the student's
behalf.
"""
import json
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, HttpUrl, StringConstraints
from typing import Annotated

from .. import job_sources, match
from ..catalog import jobs as job_data
from ..catalog import role as role_pack
from ..db import engine
from ..deps import query, student

router = APIRouter(prefix="/api", tags=["jobs"])
JOBS = {job["id"]: job for job in job_data()}
STATUSES = ["saved", "applied", "oa", "interview", "offer", "rejected"]


def lookup_job(db, job_id: str) -> dict:
    if job_id in JOBS:
        return JOBS[job_id]
    row = query(db, "SELECT payload FROM imported_jobs WHERE id=:id", id=job_id).first()
    if not row:
        raise HTTPException(404, "Job unavailable.")
    return json.loads(row[0])


def cached_live(db, owner: str) -> list[dict]:
    cutoff = int(time.time()) - job_sources.config()["ttl_hours"] * 3600
    rows = query(db, "SELECT payload FROM imported_jobs WHERE fetched >= :cutoff OR id IN "
                     "(SELECT job FROM saved_jobs WHERE student=:owner) ORDER BY fetched DESC",
                 cutoff=cutoff, owner=owner).all()
    return [json.loads(row[0]) for row in rows]


class PersonalApplication(BaseModel):
    company: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    role: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    apply_url: HttpUrl | None = None
    status: str = Field(default="saved", pattern=r"^(saved|applied|oa|interview|offer|rejected)$")


class ApplicationRequest(BaseModel):
    job_id: str
    status: str = Field(default="saved", pattern=r"^(saved|applied|oa|interview|offer|rejected)$")
    notes: str = Field(default="", max_length=2000)


class ApplicationUpdate(BaseModel):
    status: str | None = Field(default=None, pattern=r"^(saved|applied|oa|interview|offer|rejected)$")
    notes: str | None = Field(default=None, max_length=2000)


def saved_ids(db, owner: str) -> set[str]:
    rows = query(db, "SELECT job FROM saved_jobs WHERE student=:owner", owner=owner).all()
    return {row[0] for row in rows}


def decorate(job: dict, profile: dict, saved: set[str]) -> dict:
    fit = match.job_fit(profile, job)
    return {**job, "saved": job["id"] in saved, "match": fit}


@router.get("/jobs")
def list_jobs(
    q: str = "",
    role: str = "",
    location: str = "",
    mode: str = "",
    experience: str = "",
    min_fit: int = 0,
    saved_only: bool = False,
    sort: str = "fit",
    live: bool = False,
    u=Depends(student),
):
    profile = json.loads(u["profile"])
    with engine.connect() as db:
        saved = saved_ids(db, u["id"])
        extra = cached_live(db, u["id"]) if live or saved_only else []
    source = list(JOBS.values()) + extra
    results = []
    for job in source:
        if role and role not in (job["role_id"], job["role"]):
            continue
        if location and location.lower() not in job["location"].lower():
            continue
        if mode and mode.lower() != job["mode"].lower():
            continue
        if experience and experience.lower() != job["experience"].lower():
            continue
        if saved_only and job["id"] not in saved:
            continue
        if q:
            haystack = " ".join(
                [job["company"], job["role"], job["location"], job["description"], *job["skills"]]
            ).lower()
            if q.lower() not in haystack:
                continue
        item = decorate(job, profile, saved)
        if item["match"]["fit"] < min_fit:
            continue
        results.append(item)
    if sort == "new":
        results.sort(key=lambda item: item["posted"], reverse=True)
    else:
        results.sort(key=lambda item: item["match"]["fit"], reverse=True)
    return {
        "total": len(results),
        "live_count": len(extra),
        "jobs": results,
        "live": job_sources.status(),
        "filters": {
            "roles": sorted({(job["role_id"], job["role"]) for job in source}),
            "locations": sorted({job["location"] for job in source}),
            "modes": sorted({job["mode"] for job in source}),
            "experience": sorted({job["experience"] for job in source}),
        },
    }


class RefreshRequest(BaseModel):
    role_id: str = "software-engineer"
    location: str = ""


@router.post("/jobs/refresh")
def refresh_live(body: RefreshRequest, u=Depends(student)):
    if not job_sources.status()["enabled"]:
        raise HTTPException(422, "Live jobs are not configured. Set JOBS_PROVIDER and JOBS_API_KEY.")
    pack = role_pack(body.role_id)
    if not pack:
        raise HTTPException(404, "Unknown role.")
    try:
        jobs = job_sources.fetch(pack["name"], body.role_id, body.location)
    except job_sources.JobProviderError:
        raise HTTPException(503, "Live listings are unavailable. Retry later or browse curated jobs.") from None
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
    return {"fetched": len(jobs), "jobs": jobs}


@router.get("/jobs/{job_id}")
def get_job(job_id: str, u=Depends(student)):
    profile = json.loads(u["profile"])
    with engine.connect() as db:
        job = lookup_job(db, job_id)
        saved = saved_ids(db, u["id"])
    return decorate(job, profile, saved)


@router.post("/jobs/{job_id}/save")
def toggle_save(job_id: str, u=Depends(student)):
    with engine.begin() as db:
        lookup_job(db, job_id)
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


def apply_row(row) -> dict:
    data = dict(row)
    job = JOBS.get(data["job"])
    data["apply_url"] = data.get("apply_url") or (job["apply_url"] if job else None)
    stored = data.pop("skill_list", None)
    data["skills"] = json.loads(stored) if stored else (job["skills"] if job else [])
    return data


@router.get("/tracker")
def tracker(u=Depends(student)):
    with engine.connect() as db:
        rows = query(
            db,
            "SELECT * FROM applications WHERE student=:owner ORDER BY updated DESC",
            owner=u["id"],
        ).mappings().all()
    items = [apply_row(row) for row in rows]
    counts = {status: sum(1 for item in items if item["status"] == status) for status in STATUSES}
    return {"items": items, "counts": counts, "statuses": STATUSES}


@router.post("/tracker")
def add_application(body: ApplicationRequest, u=Depends(student)):
    now = int(time.time())
    with engine.begin() as db:
        job = lookup_job(db, body.job_id)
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
                "INSERT INTO applications (id,student,job,company,role,location,status,applied,updated,notes,apply_url,skill_list) "
                "VALUES (:id,:owner,:job,:company,:role,:location,:status,:applied,:updated,:notes,:url,:skills)",
                id=application_id,
                owner=u["id"],
                job=job["id"],
                url=job["apply_url"],
                skills=json.dumps(job["skills"]),
                company=job["company"],
                role=job["role"],
                location=job["location"],
                status=body.status,
                applied=now if body.status != "saved" else None,
                updated=now,
                notes=body.notes,
            )
        row = query(
            db,
            "SELECT * FROM applications WHERE id=:id AND student=:owner",
            id=application_id,
            owner=u["id"],
        ).mappings().first()
    return apply_row(row)


@router.post("/tracker/personal")
def add_personal(body: PersonalApplication, u=Depends(student)):
    application_id = str(uuid.uuid4())
    now = int(time.time())
    with engine.begin() as db:
        query(db, "INSERT INTO applications (id,student,job,company,role,status,applied,updated,apply_url) "
                  "VALUES (:id,:owner,:job,:company,:role,:status,:applied,:now,:url)",
              id=application_id, owner=u["id"], job="personal-" + application_id,
              company=body.company, role=body.role, status=body.status,
              applied=None if body.status == "saved" else now, now=now,
              url=str(body.apply_url) if body.apply_url else None)
    return {"id": application_id}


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
        status = body.status or row["status"]
        notes = row["notes"] if body.notes is None else body.notes
        now = int(time.time())
        query(
            db,
            "UPDATE applications SET status=:status,notes=:notes,updated=:updated,"
            "applied=CASE WHEN :status <> 'saved' AND applied IS NULL THEN :updated ELSE applied END "
            "WHERE id=:id AND student=:owner",
            status=status,
            notes=notes,
            updated=now,
            id=application_id,
            owner=u["id"],
        )
        updated = query(
            db,
            "SELECT * FROM applications WHERE id=:id AND student=:owner",
            id=application_id,
            owner=u["id"],
        ).mappings().first()
    return apply_row(updated)


@router.delete("/tracker/{application_id}")
def delete_application(application_id: str, u=Depends(student)):
    with engine.begin() as db:
        result = query(
            db,
            "DELETE FROM applications WHERE id=:id AND student=:owner",
            id=application_id,
            owner=u["id"],
        )
        if result.rowcount != 1:
            raise HTTPException(404, "Application unavailable.")
    return {"ok": True}
