import io
import json
import os
import secrets
import time
import uuid
import zipfile
from typing import Literal
from xml.sax.saxutils import escape

from docx import Document
from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field
from pypdf import PdfReader
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from sqlalchemy.exc import IntegrityError

from .db import engine
from .deps import digest, password_hash, query, student
from . import evidence as ev
from .routes import ai as ai_routes
from .routes import catalog as catalog_routes
from .routes import dashboard as dashboard_routes
from .routes import insights as insights_routes
from .routes import interview as interview_routes
from .routes import jobs as jobs_routes
from .routes import practice as practice_routes
from .routes import roadmap as roadmap_routes

app = FastAPI(title="PlacementPilot")


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("sec-fetch-site") == "cross-site":
        return Response(status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=10, max_length=128)


@app.post("/api/auth/{action}")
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


@app.get("/api/workspace")
def workspace(u=Depends(student)):
    with engine.connect() as db:
        items = query(db, "SELECT id,title FROM analyses WHERE student=:id ORDER BY title,id", id=u["id"]).mappings().all()
    return dict(email=u["email"], profile=json.loads(u["profile"]), items=items, role=ev.ROLE, sample=ev.DEMO_JD)


class Source(BaseModel):
    raw: str = Field(min_length=1, max_length=100000)


class Profile(Source):
    sections: dict[str, list[str]]


@app.post("/api/parse/resume")
def parse_resume(body: Source, u=Depends(student)):
    return ev.resume_sections(body.raw)


@app.post("/api/parse/target")
def parse_target(body: Source, u=Depends(student)):
    return ev.parse_target(body.raw)


@app.post("/api/upload")
async def upload(file: UploadFile, u=Depends(student)):
    data = await file.read(5_000_001)
    if len(data)>5_000_000:
        raise HTTPException(413, "Upload a file under 5 MB or paste its text.")
    name = (file.filename or "").lower()
    try:
        if name.endswith(".pdf"):
            document = PdfReader(io.BytesIO(data))
            if len(document.pages)>40:
                raise HTTPException(422, "Choose up to 40 pages or paste your text.")
            raw = "\n".join(page.extract_text() or "" for page in document.pages)
        elif name.endswith(".docx"):
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                if sum(i.file_size for i in archive.infolist())>25_000_000:
                    raise HTTPException(413, "Document too large after expansion.")
            doc = Document(io.BytesIO(data))
            raw = "\n".join([p.text for p in doc.paragraphs] + [cell.text for table in doc.tables for row in table.rows for cell in row.cells])
        else:
            raise HTTPException(415, "Choose PDF or DOCX, or paste text.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Could not read the document. Paste its text instead.")
    if not raw.strip() or len(raw)>100000:
        raise HTTPException(422, "No usable text extracted. Paste your resume text instead.")
    return dict(raw=raw, sections=ev.resume_sections(raw))


@app.put("/api/profile")
def save_profile(body: Profile, u=Depends(student)):
    if set(body.sections) != {"summary", *ev.SECTIONS} or not any(line.strip() for lines in body.sections.values() for line in lines):
        raise HTTPException(422, "Review the resume sections first.")
    with engine.begin() as db:
        query(db, "UPDATE students SET profile=:profile WHERE id=:id", profile=body.model_dump_json(), id=u["id"])
    return {"ok": True}


class Target(Source):
    title: str = Field(min_length=1, max_length=180)
    kind: Literal["Placement notice", "Role template"]
    target: dict[str, list[str]]


def present(id, s, revision):
    return dict(id=id, revision=revision, **s, report=ev.report(s), proposals=ev.proposals(s))


@app.post("/api/analyses")
def create(body: Target, u=Depends(student)):
    profile = json.loads(u["profile"])
    if not profile:
        raise HTTPException(422, "Save the reviewed master resume first.")
    if set(body.target) != {"required", "preferred", "responsibilities", "eligibility", "deadlines"}:
        raise HTTPException(422, "Review the target fields first.")
    target = body.target.copy()
    for group in ("required", "preferred"):
        target[group] = ev.distinct(target[group])
    s = dict(title=body.title, kind=body.kind, notice=body.raw, target=target, sections=profile["sections"],
             original=profile["raw"], decisions={}, approved=[])
    id = str(uuid.uuid4())
    with engine.begin() as db:
        query(db, "INSERT INTO analyses (id,student,title,snapshot) VALUES (:id,:student,:title,:data)",
              id=id, student=u["id"], title=body.title, data=json.dumps(s))
    return present(id, s, 0)


def owned(db, id, owner):
    row = query(db, "SELECT snapshot,revision FROM analyses WHERE id=:id AND student=:owner", id=id, owner=owner).first()
    if not row:
        raise HTTPException(404, "Analysis unavailable.")
    return json.loads(row.snapshot), row.revision


@app.get("/api/analyses/{id}")
def get_analysis(id: str, u=Depends(student)):
    with engine.connect() as db:
        return present(id, *owned(db, id, u["id"]))


class Change(BaseModel):
    action: Literal["decision", "approval"]
    revision: int
    key: str
    kind: Literal["confirmed", "learning", "unresolved"] = "unresolved"
    detail: str = Field(default="", max_length=1200)
    enabled: bool = False


@app.patch("/api/analyses/{id}")
def change(id: str, body: Change, u=Depends(student)):
    with engine.begin() as db:
        s, rev = owned(db, id, u["id"])
        if rev != body.revision:
            raise HTTPException(409, "This version changed. Reopen it before editing.")
        if body.action == "decision":
            if body.key not in s["target"]["required"] + s["target"]["preferred"]:
                raise HTTPException(422, "Unknown skill.")
            if body.kind == "confirmed" and not (ev.concrete(body.detail) and ev.mentions(body.key, body.detail)):
                raise HTTPException(422, "Name the skill and describe a specific activity, for example what you built or tested.")
            s["decisions"][body.key] = dict(kind=body.kind, detail=body.detail.strip() if body.kind=="confirmed" else "")
            s["approved"] = [k for k in s["approved"] if k!="fact:"+body.key]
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
    return present(id, s, rev+1)


@app.get("/api/analyses/{id}/pdf")
def pdf(id: str, u=Depends(student)):
    with engine.connect() as db:
        s, _ = owned(db, id, u["id"])
    stream = io.BytesIO()
    styles = getSampleStyleSheet()
    flow = []
    for section, lines in ev.version(s).items():
        if not lines:
            continue
        if section != "summary":
            flow.append(Paragraph(section.title(), styles["Heading2"]))
        for line in lines:
            flow.extend([Paragraph(escape(line), styles["BodyText"]), Spacer(1, 3)])
    SimpleDocTemplate(stream, pagesize=A4, title=s["title"]).build(flow)
    return Response(stream.getvalue(), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="tailored-resume.pdf"'})


@app.get("/api/health")
def health():
    return {"ok": True, "app": "PlacementPilot"}


for module in (
    catalog_routes,
    insights_routes,
    roadmap_routes,
    practice_routes,
    jobs_routes,
    interview_routes,
    dashboard_routes,
    ai_routes,
):
    app.include_router(module.router)
