"""Résumé review, improved draft and its PDF.

Reviews are cached per analysis revision, so changing an evidence decision
invalidates the old review automatically.
"""
from __future__ import annotations

import hashlib
import io
import json
import time
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, HTTPException, Response
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from .. import evidence, llm, match, review
from ..catalog import TAXONOMY
from ..db import engine
from ..deps import owned_analysis, query, student

router = APIRouter(prefix="/api", tags=["review"])

REVIEW_FORMAT_VERSION = 9

CONTENT_ORDER = [
    "header", "summary", "coursework", "skills", "projects", "experience", "education", "achievements",
    "certifications", "other",
]


def review_version():
    config = llm.settings()
    identity = (config["base"] + "|" + config["model"]).encode()
    return [REVIEW_FORMAT_VERSION, TAXONOMY["version"], config["provider"], hashlib.sha256(identity).hexdigest()[:16]]


def _role_name(snapshot: dict) -> str:
    return snapshot.get("title") or "target role"


def _build(db, analysis_id: str, owner: str, snapshot: dict, revision: int) -> dict:
    insight = match.insights(snapshot)
    payload = review.build_review(snapshot, insight, _role_name(snapshot))
    payload["format_version"] = review_version()
    payload["revision"] = revision
    now = int(time.time())
    query(
        db,
        "INSERT INTO analysis_reviews (analysis,student,revision,provider,payload,created) "
        "VALUES (:analysis,:student,:revision,:provider,:payload,:created) "
        "ON CONFLICT(analysis,revision) DO UPDATE SET provider=excluded.provider, "
        "payload=excluded.payload, created=excluded.created",
        analysis=analysis_id,
        student=owner,
        revision=revision,
        provider=payload["provider"],
        payload=json.dumps(payload),
        created=now,
    )
    return payload


def _cached(analysis_id: str, owner: str, revision: int, db) -> dict | None:
    row = query(
        db,
        "SELECT payload FROM analysis_reviews WHERE analysis=:analysis AND student=:owner AND revision=:revision",
        analysis=analysis_id,
        owner=owner,
        revision=revision,
    ).mappings().first()
    payload = json.loads(row["payload"]) if row else {}
    return payload if payload.get("format_version") == review_version() else None


@router.get("/analyses/{analysis_id}/review")
def get_review(analysis_id: str, u=Depends(student)):
    with engine.connect() as db:
        _, revision = owned_analysis(db, analysis_id, u["id"])
        cached = _cached(analysis_id, u["id"], revision, db)
    if cached:
        return cached
    with engine.begin() as db:
        snapshot, revision = owned_analysis(db, analysis_id, u["id"])
        return _build(db, analysis_id, u["id"], snapshot, revision)


@router.post("/analyses/{analysis_id}/review")
def refresh_review(analysis_id: str, u=Depends(student)):
    with engine.begin() as db:
        snapshot, revision = owned_analysis(db, analysis_id, u["id"])
        return _build(db, analysis_id, u["id"], snapshot, revision)


@router.get("/analyses/{analysis_id}/resume.pdf")
def suggested_pdf(analysis_id: str, u=Depends(student)):
    with engine.begin() as db:
        snapshot, revision = owned_analysis(db, analysis_id, u["id"])
        payload = _cached(analysis_id, u["id"], revision, db) or _build(
            db, analysis_id, u["id"], snapshot, revision
        )
    written = payload["rewritten"]
    if evidence.has_coaching_placeholder({key: written.get(key, []) for key in CONTENT_ORDER}):
        raise HTTPException(422, "Replace the unfinished coaching placeholder before exporting.")
    styles = getSampleStyleSheet()
    flow = []
    for section in CONTENT_ORDER:
        lines = [line for line in written.get(section, []) if str(line).strip()]
        if not lines:
            continue
        if section not in {"header", "summary"}:
            flow.append(Paragraph(escape(section.title()), styles["Heading2"]))
        for index, line in enumerate(lines):
            style = "Heading1" if section == "summary" and index == 0 and len(line) <= 60 else "BodyText"
            flow.extend([Paragraph(escape(line), styles[style]), Spacer(1, 3)])
    stream = io.BytesIO()
    SimpleDocTemplate(stream, pagesize=A4, title=written.get("title") or "Suggested résumé").build(flow)
    return Response(
        stream.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="suggested-resume.pdf"'},
    )
