"""Seeded job discovery, fit scoring and an application tracker.

Openings are a curated demo dataset. "Apply" always opens the company's own
career page; PlacementPilot never submits an application on the student's
behalf.
"""
import json
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import match
from ..catalog import jobs as job_data
from ..db import engine
from ..deps import query, student

router = APIRouter(prefix="/api", tags=["jobs"])
JOBS = {job["id"]: job for job in job_data()}
STATUSES = ["saved", "applied", "oa", "interview", "offer", "rejected"]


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
    u=Depends(student),
):
    profile = json.loads(u["profile"])
    with engine.connect() as db:
        saved = saved_ids(db, u["id"])
    results = []
    for job in JOBS.values():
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
        "jobs": results,
        "filters": {
            "roles": sorted({(job["role_id"], job["role"]) for job in JOBS.values()}),
            "locations": sorted({job["location"] for job in JOBS.values()}),
            "modes": sorted({job["mode"] for job in JOBS.values()}),
            "experience": sorted({job["experience"] for job in JOBS.values()}),
        },
    }


@router.get("/jobs/{job_id}")
def get_job(job_id: str, u=Depends(student)):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Job unavailable.")
    profile = json.loads(u["profile"])
    with engine.connect() as db:
        saved = saved_ids(db, u["id"])
    return decorate(job, profile, saved)


@router.post("/jobs/{job_id}/save")
def toggle_save(job_id: str, u=Depends(student)):
    if job_id not in JOBS:
        raise HTTPException(404, "Job unavailable.")
    with engine.begin() as db:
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
    data["apply_url"] = job["apply_url"] if job else None
    data["skills"] = job["skills"] if job else []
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
    job = JOBS.get(body.job_id)
    if not job:
        raise HTTPException(404, "Job unavailable.")
    now = int(time.time())
    with engine.begin() as db:
        existing = query(
            db,
            "SELECT * FROM applications WHERE student=:owner AND job=:job",
            owner=u["id"],
            job=body.job_id,
        ).mappings().first()
        if existing:
            query(
                db,
                "UPDATE applications SET status=:status,updated=:updated,applied=COALESCE(applied,:now),notes=:notes "
                "WHERE id=:id AND student=:owner",
                status=body.status,
                updated=now,
                now=now,
                notes=body.notes or existing["notes"],
                id=existing["id"],
                owner=u["id"],
            )
            application_id = existing["id"]
        else:
            application_id = str(uuid.uuid4())
            query(
                db,
                "INSERT INTO applications (id,student,job,company,role,location,status,applied,updated,notes) "
                "VALUES (:id,:owner,:job,:company,:role,:location,:status,:applied,:updated,:notes)",
                id=application_id,
                owner=u["id"],
                job=job["id"],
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
