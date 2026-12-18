from collections import OrderedDict, deque
from threading import Lock

import io
import json
import logging
import os
import secrets
import time
import uuid
import zipfile
from typing import Literal

from docx import Document
from docx.table import Table
from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field
from pypdf import PdfReader
from sqlalchemy.exc import IntegrityError

from starlette.concurrency import run_in_threadpool

from .requirements_parser import normalize_target
from .body_limit import APIBodyLimit
from .documents import page_text, reviewed_pdf_pages
from .ocr import OcrUnavailable, recognize_pages
from .db import engine
from .deps import owned_analysis, digest, password_hash, query, student
from . import evidence as ev, llm
from .routes import ai as ai_routes
from .routes import assistant as assistant_routes
from .routes import catalog as catalog_routes
from .routes import dashboard as dashboard_routes
from .routes import insights as insights_routes
from .routes import interview as interview_routes
from .routes import jobs as jobs_routes
from .routes import practice as practice_routes
from .routes import review as review_routes
from .routes import roadmap as roadmap_routes

app = FastAPI(title="PlacementPilot")
app.add_middleware(APIBodyLimit)


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("sec-fetch-site") == "cross-site":
        return Response(status_code=403)
    trace_id = uuid.uuid4().hex
    started = time.perf_counter()
    context = llm.request_session.set(digest(request.cookies.get("pp_session", "")))
    try:
        response = await call_next(request)
    finally:
        llm.request_session.reset(context)
    route = request.scope.get("route")
    logging.getLogger("placementpilot.requests").info(
        "request_complete", extra={"request_id": trace_id, "route": getattr(route, "path", "static"),
                                   "status": response.status_code,
                                   "duration_ms": round((time.perf_counter() - started) * 1000, 1)})
    response.headers["X-Request-ID"] = trace_id
    response.headers["Cache-Control"] = "no-store"
    return response


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=10, max_length=128)


# Single-process local deployment. Bound both retained origins and work per request.
_auth_attempts = OrderedDict()
_auth_lock = Lock()


def limit_auth(request: Request):
    origin = request.client.host if request.client else "local"
    now = time.monotonic()
    with _auth_lock:
        history = _auth_attempts.setdefault(origin, deque())
        _auth_attempts.move_to_end(origin)
        if len(_auth_attempts) > 4096:
            _auth_attempts.popitem(last=False)
        while history and history[0] <= now - 60:
            history.popleft()
        if len(history) >= 20:
            raise HTTPException(429, "Too many authentication attempts. Retry in a minute.",
                                headers={"Retry-After": "60"})
        history.append(now)


@app.post("/api/auth/{action}", dependencies=[Depends(limit_auth)])
def auth(action: Literal["register", "login"], credentials: Credentials, response: Response):
    email = credentials.email.lower()
    with engine.begin() as db:
        if action == "register":
            salt = secrets.token_bytes(16)
            stored = salt.hex() + "." + password_hash(credentials.password, salt)
            try:
                query(db, "INSERT INTO students VALUES (:id,:email,:pw,:profile)", id=str(uuid.uuid4()),
                      email=email, pw=stored, profile="{}")
            except IntegrityError:
                raise HTTPException(409, "Email already registered.")
        row = query(db, "SELECT id,password FROM students WHERE email=:email", email=email).mappings().first()
        salt, hashed = row["password"].split(".") if row else ("00"*16, "")
        if not secrets.compare_digest(password_hash(credentials.password, bytes.fromhex(salt)), hashed):
            raise HTTPException(401, "Invalid email or password.")
        token = secrets.token_urlsafe(32)
        query(db, "INSERT INTO sessions VALUES (:token,:student,:expires)", token=digest(token), student=row["id"], expires=int(time.time())+86400)
    response.set_cookie("pp_session", token, httponly=True, samesite="strict", max_age=86400,
                        secure=os.getenv("COOKIE_SECURE", "false").lower()=="true")
    return {"email": email}


@app.post("/api/logout")
def logout(response: Response, pp_session: str = Cookie(default="")):
    with engine.begin() as db:
        query(db, "DELETE FROM sessions WHERE token=:token", token=digest(pp_session))
    response.delete_cookie("pp_session")
    return {"ok": True}


class AccountDeletion(BaseModel):
    password: str = Field(min_length=1, max_length=128)


@app.delete("/api/account")
def delete_account(body: AccountDeletion, response: Response, u=Depends(student)):
    salt, stored = u["password"].split(".")
    if not secrets.compare_digest(stored, password_hash(body.password, bytes.fromhex(salt))):
        raise HTTPException(403, "Enter your current password to delete the account.")
    tables = ("application_events", "preparation_tasks", "preparation_preferences", "job_preferences",
              "opportunities", "approved_exports", "interview_focus", "analysis_reviews", "roadmaps", "attempts", "saved_jobs", "applications",
              "interview_sessions", "analyses", "resume_versions", "sessions")
    with engine.begin() as db:
        for table in tables:
            query(db, f"DELETE FROM {table} WHERE student=:owner", owner=u["id"])
        query(db, "DELETE FROM students WHERE id=:owner", owner=u["id"])
    ai_routes.clear_owner_cache(u["id"])
    response.delete_cookie("pp_session")
    return {"ok": True}


@app.get("/api/workspace")
def workspace(u=Depends(student)):
    with engine.connect() as db:
        items = query(db, "SELECT id,title FROM analyses WHERE student=:id ORDER BY title,id", id=u["id"]).mappings().all()
    profile = json.loads(u["profile"])
    if profile and (profile.get("details") or {}).get("catalogue_version") != ev.TAXONOMY_VERSION:
        profile["details"] = ev.profile_details(profile.get("sections", {}))
    return dict(email=u["email"], profile=profile, items=items, role=ev.ROLE, sample=ev.DEMO_JD)


class Source(BaseModel):
    raw: str = Field(min_length=1, max_length=100000)


class Profile(Source):
    column_pages: list[int] = Field(default_factory=list, max_length=40)
    sections: dict[str, list[str]]
    normalized_raw: str = ""
    details: dict | None = None


@app.post("/api/parse/resume")
def parse_resume(body: Source, u=Depends(student)):
    return ev.resume_sections(body.raw)


@app.post("/api/parse/target")
def parse_target(body: Source, u=Depends(student)):
    if not body.raw.strip():
        raise HTTPException(422, "Paste a job description or select a role template.")
    return ev.parse_target(body.raw)


async def document_text(file: UploadFile, allow_txt: bool = False, column_pages=None, reviewed_pages=None) -> str:
    data = await file.read(5_000_001)
    if len(data)>5_000_000:
        raise HTTPException(413, "Upload a file under 5 MB or paste its text.")
    name = (file.filename or "").lower()
    try:
        if name.endswith(".pdf"):
            if b"%PDF-" not in data[:1024]:
                raise HTTPException(422, "Invalid PDF signature. Choose a PDF or paste its text.")
            document = PdfReader(io.BytesIO(data))
            if len(document.pages)>40:
                raise HTTPException(422, "Choose up to 40 pages or paste your text.")
            pages = [page_text(page, column_pages) for page in document.pages]
            scans = [index for index, text in enumerate(pages)
                     if not text.strip() and len(document.pages[index].images)]
            if scans:
                try:
                    recognized = await run_in_threadpool(recognize_pages, data, scans)
                except OcrUnavailable as error:
                    raise HTTPException(422, str(error)) from None
                for index, text in zip(scans, recognized):
                    pages[index] = text
            raw = "\n".join(pages)
            if reviewed_pages is not None:
                reviewed_pages.extend(await run_in_threadpool(reviewed_pdf_pages, data, pages, column_pages or []))
        elif name.endswith(".docx"):
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                if "word/document.xml" not in archive.namelist():
                    raise HTTPException(422, "This file is not a Word document.")
                if sum(i.file_size for i in archive.infolist())>25_000_000:
                    raise HTTPException(413, "Document too large after expansion.")
            doc = Document(io.BytesIO(data))
            lines = []
            for block in doc.iter_inner_content():
                if isinstance(block, Table):
                    lines.extend(cell.text for row in block.rows for cell in row.cells)
                else:
                    lines.append(block.text)
            raw = "\n".join(lines)
        elif allow_txt and name.endswith(".txt"):
            raw = data.decode("utf-8-sig")
        else:
            formats = "PDF, DOCX or TXT" if allow_txt else "PDF or DOCX"
            raise HTTPException(415, f"Choose {formats}, or paste text.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Could not read the document. Paste its text instead.")
    if not raw.strip():
        raise HTTPException(422, "No readable text found. Paste the text instead.")
    if len(raw) > 100000:
        raise HTTPException(422, "Use up to 100,000 characters. Paste a shorter excerpt.")
    return raw


@app.post("/api/documents/text")
async def read_document(file: UploadFile, u=Depends(student)):
    return {"raw": await document_text(file, allow_txt=True)}


@app.post("/api/upload")
async def upload(file: UploadFile, u=Depends(student)):
    column_pages = []
    reviewed_pages = []
    raw = await document_text(file, allow_txt=True, column_pages=column_pages, reviewed_pages=reviewed_pages)
    # Keep the untouched upload in ``raw`` and parse the repaired reading order
    # in ``normalized_raw`` so a candidate can compare both.
    normalized_raw = "\n".join(reviewed_pages) or raw
    sections = ev.resume_sections(normalized_raw)
    return dict(raw=raw, normalized_raw=normalized_raw, sections=sections,
                column_pages=column_pages, details=ev.profile_details(sections))


@app.put("/api/profile")
def save_profile(body: Profile, u=Depends(student)):
    required = {"summary", "education", "skills", "projects", "experience", "achievements"}
    allowed = {"header", "summary", "other", *ev.SECTIONS}
    if not required <= body.sections.keys() <= allowed or not any(line.strip() for lines in body.sections.values() for line in lines):
        raise HTTPException(422, "Review the resume sections first.")
    body.sections["skills"] = ev.reviewed_skill_lines(body.sections["skills"])
    profile = body.model_dump()
    profile["normalized_raw"] = profile.get("normalized_raw") or body.raw
    # Rebuild from the reviewed sections so the structured view always matches
    # the text the student is about to use.
    profile["details"] = ev.profile_details(body.sections)
    with engine.begin() as db:
        query(db, "UPDATE students SET profile=:profile WHERE id=:id", profile=json.dumps(profile), id=u["id"])
    return {"ok": True}


class SummaryRequest(BaseModel):
    sections: dict[str, list[str]]


@app.post("/api/profile/summary-suggestion")
def summary_suggestion(body: SummaryRequest, u=Depends(student)):
    """Optional AI draft. It is never saved until the student approves it."""
    result = ev.summary_suggestion(body.sections)
    if not result:
        raise HTTPException(503, "AI summary unavailable. Retry or write your own summary.")
    return result


class ResumeVersionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    profile: Profile


@app.get("/api/profile/versions")
def list_resume_versions(u=Depends(student)):
    with engine.connect() as db:
        rows = query(
            db, "SELECT id, name, profile, created FROM resume_versions WHERE student=:owner ORDER BY created DESC LIMIT 20",
            owner=u["id"],
        ).mappings().all()
    items = []
    for row in rows:
        try:
            prof = json.loads(row["profile"])
        except (TypeError, ValueError):
            prof = {}
        items.append({"id": row["id"], "name": row["name"], "created": row["created"], "profile": prof})
    return {"items": items}


@app.post("/api/profile/versions")
def save_resume_version(body: ResumeVersionRequest, u=Depends(student)):
    vid = str(uuid.uuid4())
    now = int(time.time())
    prof = body.profile.model_dump()
    prof["details"] = ev.profile_details(prof.get("sections", {}))
    with engine.begin() as db:
        query(
            db,
            "INSERT INTO resume_versions (id, student, name, profile, created) VALUES (:id, :owner, :name, :profile, :created)",
            id=vid, owner=u["id"], name=body.name.strip(), profile=json.dumps(prof), created=now,
        )
    return {"id": vid, "name": body.name.strip(), "created": now, "profile": prof}


@app.delete("/api/profile/versions/{version_id}")
def delete_resume_version(version_id: str, u=Depends(student)):
    with engine.begin() as db:
        res = query(db, "DELETE FROM resume_versions WHERE id=:id AND student=:owner", id=version_id, owner=u["id"])
        if not res.rowcount:
            raise HTTPException(404, "Version unavailable.")
    return {"ok": True}


class CheckerReference(BaseModel):
    name: str = Field(default="", max_length=150)
    fit: float | None = Field(default=None, ge=0, le=100)
    ats: float | None = Field(default=None, ge=0, le=100)
    notes: str = Field(default="", max_length=100000)


class Target(Source):
    reference: CheckerReference | None = None
    title: str = Field(min_length=1, max_length=180)
    kind: Literal["Placement notice", "Role template"]
    target: dict[str, list[str]]


def reviewed_target(fields):
    if set(fields) - {"review"} != {"required", "preferred", "responsibilities", "eligibility", "deadlines"}:
        raise HTTPException(422, "Review the target fields first.")
    if sum(len(line) for values in fields.values() for line in values) > 100000:
        raise HTTPException(422, "Use up to 100,000 characters of reviewed requirements.")
    return normalize_target(fields)


def profile_version(profile):
    return digest(json.dumps([profile.get("raw") or "", profile.get("sections") or {}, profile.get("column_pages") or []], sort_keys=True))


def present(id, s, revision):
    report_data = ev.report(s)
    proposals = ev.proposals(s, report_data=report_data)
    tailored = ev.version(s, items=proposals)
    return dict(id=id, revision=revision, **s, report=report_data, proposals=proposals,
                tailored=tailored, project_blocks=ev.project_blocks(tailored.get("projects", [])))


@app.post("/api/analyses")
def create(body: Target, u=Depends(student)):
    profile = json.loads(u["profile"])
    if not profile:
        raise HTTPException(422, "Save the reviewed master resume first.")
    if not body.title.strip() or not body.raw.strip():
        raise HTTPException(422, "Provide a job title and description.")
    target = reviewed_target(body.target)
    s = dict(title=body.title, kind=body.kind, notice=body.raw, target=target, profile_version=profile_version(profile), sections=profile["sections"],
             original=profile["raw"], column_pages=profile.get("column_pages", []), decisions={}, approved=[])
    if body.reference:
        s["reference"] = body.reference.model_dump()
    id = str(uuid.uuid4())
    with engine.begin() as db:
        query(db, "INSERT INTO analyses (id,student,title,snapshot) VALUES (:id,:student,:title,:data)",
              id=id, student=u["id"], title=body.title, data=json.dumps(s))
    return present(id, s, 0)


@app.get("/api/analyses/{id}")
def get_analysis(id: str, u=Depends(student)):
    with engine.connect() as db:
        snapshot, revision = owned_analysis(db, id, u["id"])
    current = json.loads(u["profile"])
    changed = (snapshot.get("profile_version") or profile_version({**snapshot, "raw": snapshot.get("original")})) != profile_version(current)
    return {**present(id, snapshot, revision), "profile_changed": changed}


class Change(BaseModel):
    action: Literal["decision", "approval", "detail", "reference", "requirements", "refresh_profile"]
    target: dict[str, list[str]] | None = None
    revision: int
    key: str = ""
    kind: Literal["confirmed", "learning", "unresolved"] = "unresolved"
    detail: str = Field(default="", max_length=4000)
    old: str = Field(default="", max_length=4000)
    enabled: bool = False
    section: str = Field(default="projects", max_length=40)
    name: str = Field(default="", max_length=150)
    fit: float | None = Field(default=None, ge=0, le=100)
    ats: float | None = Field(default=None, ge=0, le=100)
    notes: str = Field(default="", max_length=100000)


@app.patch("/api/analyses/{id}")
def change(id: str, body: Change, u=Depends(student)):
    with engine.begin() as db:
        s, rev = owned_analysis(db, id, u["id"])
        if rev != body.revision:
            raise HTTPException(409, "This version changed. Reopen it before editing.")
        if body.action == "requirements":
            s["target"] = reviewed_target(body.target or {})
            valid = set(s["target"]["required"] + s["target"]["preferred"])
            s["decisions"] = {k: v for k, v in s["decisions"].items() if k in valid}
            s["approved"] = []
        elif body.action == "refresh_profile":
            profile = json.loads(query(db, "SELECT profile FROM students WHERE id=:id", id=u["id"]).scalar_one())
            if not profile:
                raise HTTPException(422, "Save your reviewed résumé first.")
            s.update(original=profile["raw"], sections=profile["sections"], column_pages=profile.get("column_pages", []),
                     profile_version=profile_version(profile), decisions={}, approved=[])
        elif body.action == "decision":
            if body.key not in s["target"]["required"] + s["target"]["preferred"]:
                raise HTTPException(422, "Unknown skill.")
            if body.kind == "confirmed" and not (ev.concrete(body.detail) and ev.mentions(body.key, body.detail)):
                raise HTTPException(422, "Name the skill and describe a specific activity, for example what you built or tested.")
            s["decisions"][body.key] = dict(kind=body.kind, detail=body.detail.strip() if body.kind=="confirmed" else "")
            s["approved"] = [k for k in s["approved"] if k!="fact:"+body.key]
        elif body.action == "detail":
            section = body.section.strip().lower()
            if section not in {"summary", "other", *ev.SECTIONS}:
                raise HTTPException(422, "Choose a résumé section.")
            text = body.detail.strip()
            if not text:
                raise HTTPException(422, "Add the missing detail before saving.")
            added = [line.strip() for line in text.splitlines() if line.strip()]
            existing = s.setdefault("sections", {}).setdefault(section, [])
            if section == "projects":
                s["approved"] = [key for key in s["approved"] if not key.startswith("bullet:")]
            old = body.old.strip()
            index = next((i for i, line in enumerate(existing) if line.strip() == old), None) if old else None
            if index is None:
                existing.extend(added)
            else:
                existing[index:index + 1] = added
        elif body.action == "reference":
            s["reference"] = {
                "name": body.name.strip(),
                "fit": body.fit,
                "ats": body.ats,
                "notes": body.notes.strip(),
            }
        else:
            if body.key not in [item["key"] for item in ev.proposals(s)]:
                raise HTTPException(422, "Unknown change.")
            s["approved"] = [k for k in s["approved"] if k!=body.key]
            if body.enabled:
                s["approved"].append(body.key)
        result = query(db, "UPDATE analyses SET snapshot=:s,revision=revision+1 WHERE id=:id AND student=:owner AND revision=:rev",
                       s=json.dumps(s), id=id, owner=u["id"], rev=rev)
        if result.rowcount != 1:
            raise HTTPException(409, "Reopen the updated analysis.")
    current = profile if body.action == "refresh_profile" else json.loads(u["profile"])
    snapshot_version = s.get("profile_version") or profile_version({**s, "raw": s.get("original")})
    return {**present(id, s, rev+1), "profile_changed": snapshot_version != profile_version(current)}


@app.get("/api/analyses/{id}/pdf")
def pdf(id: str, u=Depends(student)):
    with engine.connect() as db:
        s, _ = owned_analysis(db, id, u["id"])
    content = review_routes.checked_pdf(ev.version(s), s["title"], "standard")
    return Response(content, media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="tailored-resume.pdf"'})


@app.get("/api/health")
def health():
    return {"ok": True, "app": "PlacementPilot", "tailoring_export_version": 1, "jobs_version": 1, "assessment_version": 1, "tracker_version": 2, "ai_version": 2, "roadmap_version": 2, "preparation_version": 1, "review_format": review_routes.REVIEW_FORMAT_VERSION}


for module in (
    catalog_routes,
    insights_routes,
    roadmap_routes,
    practice_routes,
    jobs_routes,
    interview_routes,
    dashboard_routes,
    ai_routes,
    assistant_routes,
    review_routes,
):
    app.include_router(module.router)
