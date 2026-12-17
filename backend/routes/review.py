"""Résumé review, improved draft and its PDF.

Reviews are cached per analysis revision, so changing an evidence decision
invalidates the old review automatically.
"""
from __future__ import annotations

import base64
import hashlib
import unicodedata
from typing import Literal

from pydantic import BaseModel, Field
from pypdf import PdfReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import io
import json
import re
import time
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, HTTPException, Response
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from .. import evidence, llm, match, review
from ..catalog import TAXONOMY
from ..db import engine
from ..deps import owned_analysis, query, student

router = APIRouter(prefix="/api", tags=["review"])

REVIEW_FORMAT_VERSION = 13

CONTENT_ORDER = [
    "header", "summary", "coursework", "skills", "projects", "experience", "education", "achievements",
    "certifications", "other", "confirmed evidence",
]


def review_version():
    config = llm.settings()
    identity = (config["base"] + "|" + llm.task_model("wording", config)).encode()
    return [REVIEW_FORMAT_VERSION, TAXONOMY["version"], config["provider"], hashlib.sha256(identity).hexdigest()[:16]]


def _role_name(snapshot: dict) -> str:
    return snapshot.get("title") or "target role"


def _persist(db, analysis_id, owner, revision, payload):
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


def current_review(analysis_id, owner, refresh=False):
    with engine.connect() as db:
        snapshot, revision = owned_analysis(db, analysis_id, owner)
        if not refresh:
            cached = _cached(analysis_id, owner, revision, db)
            if cached:
                return cached
    payload = review.build_review(snapshot, match.insights(snapshot), _role_name(snapshot))
    payload["format_version"] = review_version()
    payload["revision"] = revision
    with engine.begin() as db:
        _, current = owned_analysis(db, analysis_id, owner)
        if current != revision:
            raise HTTPException(409, "The analysis changed. Reopen the review.")
        return _persist(db, analysis_id, owner, revision, payload)


@router.get("/analyses/{analysis_id}/review")
def get_review(analysis_id: str, u=Depends(student)):
    return current_review(analysis_id, u["id"])


@router.post("/analyses/{analysis_id}/review")
def refresh_review(analysis_id: str, u=Depends(student)):
    return current_review(analysis_id, u["id"], refresh=True)


@router.get("/analyses/{analysis_id}/resume.pdf")
def suggested_pdf(analysis_id: str, u=Depends(student)):
    payload = current_review(analysis_id, u["id"])
    written = payload["rewritten"]
    sections = {key: written.get(key, []) for key in CONTENT_ORDER}
    return Response(
        checked_pdf(sections, written.get("title") or "Suggested résumé", "standard"),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="suggested-resume.pdf"'},
    )


class ExportSelection(BaseModel):
    revision: int = Field(ge=0)
    template: Literal["standard", "compact", "professional"] = "standard"
    project_order: list[int] | None = Field(default=None, max_length=500)
    sections: list[str] | None = Field(default=None, max_length=32)


def checked_pdf(sections, title, template):
    if evidence.has_coaching_placeholder(sections):
        raise HTTPException(422, "Replace unfinished coaching placeholders before exporting.")
    styles = getSampleStyleSheet()
    if "ResumeVera" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("ResumeVera", "Vera.ttf"))
    glyphs = pdfmetrics.getFont("ResumeVera").face.charToGlyph
    if template == "professional":
        styles.add(ParagraphStyle(
            "ResumeProName", parent=styles["Title"], fontName="ResumeVera",
            fontSize=17, leading=21, alignment=TA_CENTER, spaceAfter=2,
            textColor=colors.HexColor("#14251f"),
        ))
        styles.add(ParagraphStyle(
            "ResumeProContact", parent=styles["BodyText"], fontName="ResumeVera",
            fontSize=9, leading=12, alignment=TA_CENTER, textColor=colors.HexColor("#58685d"),
        ))
        styles.add(ParagraphStyle(
            "ResumeProHeading", parent=styles["Heading2"], fontName="ResumeVera",
            fontSize=10.5, leading=13, spaceBefore=7, spaceAfter=3,
            textColor=colors.HexColor("#155844"),
        ))
        styles.add(ParagraphStyle(
            "ResumeProBody", parent=styles["BodyText"], fontName="ResumeVera",
            fontSize=9.5, leading=12.2, spaceAfter=1.5,
        ))
        body_style, heading_style = "ResumeProBody", "ResumeProHeading"
        header_styles = ["ResumeProName", "ResumeProContact"]
    else:
        body_style, heading_style = "BodyText", "Heading2"
        header_styles = []
    flow, expected = [], []
    for name, lines in sections.items():
        entries = [(line, body_style) for line in lines if line.strip()]
        if entries and name not in {"header", "summary"}:
            entries.insert(0, (name.title(), heading_style))
            if template == "professional":
                flow.append(HRFlowable(width="100%", thickness=.6,
                                       color=colors.HexColor("#c9d6c5"), spaceBefore=2, spaceAfter=4))
        for position, (line, style) in enumerate(entries):
            line = unicodedata.normalize("NFC", line)
            if re.search(r"\bignore (?:all |any )?(?:previous|prior) instructions\b", line, re.I):
                raise HTTPException(422, "Review the instruction embedded in the selected text before exporting.")
            if any(not char.isspace() and (unicodedata.category(char).startswith("C") or not glyphs.get(ord(char))) for char in line):
                raise HTTPException(422, "The PDF font cannot display part of the selected text. Review the affected section.")
            if template == "professional" and name == "header":
                style = header_styles[min(position, len(header_styles) - 1)]
            styles[style].fontName = "ResumeVera"
            flow.extend([Paragraph(escape(line), styles[style]), Spacer(1, 1 if template == "compact" else 4)])
            expected.append(line)
        if template == "professional" and name == "header" and entries:
            flow.append(HRFlowable(width="100%", thickness=1.1,
                                   color=colors.HexColor("#155844"), spaceBefore=2, spaceAfter=5))
    if not expected:
        raise HTTPException(422, "Select at least one section containing approved text.")
    out = io.BytesIO()
    margin = 54 if template == "professional" else 72
    SimpleDocTemplate(out, pagesize=A4, title=title,
                      leftMargin=margin, rightMargin=margin).build(flow)
    extracted = "".join(page.extract_text() for page in PdfReader(out).pages)
    def comparable(value):
        return "".join(unicodedata.normalize("NFC", value).split())
    if comparable(extracted) != comparable("".join(expected)):
        raise HTTPException(422, "The PDF could not reproduce the selected text accurately.")
    return out.getvalue()


@router.post("/analyses/{analysis_id}/approved-exports")
def approve_export(analysis_id: str, body: ExportSelection, u=Depends(student)):
    with engine.begin() as db:
        snapshot, revision = owned_analysis(db, analysis_id, u["id"])
        if revision != body.revision:
            raise HTTPException(409, "Reopen the updated analysis before exporting.")
        approved = evidence.version(snapshot)
        names = list(approved) if body.sections is None else body.sections
        if len(set(names)) != len(names) or any(k not in approved for k in names):
            raise HTTPException(422, "Choose each available section once.")
        if body.project_order is not None:
            blocks = evidence.project_blocks(approved.get("projects", []))
            if sorted(body.project_order) != list(range(len(blocks))):
                raise HTTPException(422, "Each project must appear once in the selected order.")
            approved["projects"] = [line for index in body.project_order for line in blocks[index]["lines"]]
        sections = {name: approved[name] for name in names}
        selected = json.dumps(sections, ensure_ascii=False)
        key = hashlib.sha256(json.dumps([u["id"], analysis_id, revision, body.template, selected]).encode()).hexdigest()
        if not query(db, "SELECT id FROM approved_exports WHERE id=:id", id=key).first():
            content = checked_pdf(sections, snapshot["title"], body.template)
            query(db, "INSERT INTO approved_exports (id,student,analysis,revision,title,template,sections,pdf,created) "
                  "VALUES (:id,:owner,:analysis,:revision,:title,:template,:sections,:pdf,:now) ON CONFLICT(id) DO NOTHING",
                  id=key, owner=u["id"], analysis=analysis_id, revision=revision, title=snapshot["title"],
                  template=body.template, sections=selected, pdf=base64.b64encode(content).decode(), now=int(time.time()))
    before = match.ats_checks({"raw": snapshot["original"], "sections":snapshot["sections"],
                               "column_pages":snapshot.get("column_pages", [])}, snapshot["target"])
    after = match.ats_checks({"sections":sections, "raw":"\n".join(line for lines in sections.values() for line in lines)},
                             snapshot["target"])
    return {"id": key, "revision": revision, "comparison": [
        {"label":"ATS estimate", "before":before["score"], "after":after["score"]},
        {"label":"Format checklist", "before":before["format_score"], "after":after["format_score"]},
        *[{"label":original["label"], "before":round(original["value"]), "after":round(final["value"])}
          for original, final in zip((before["keyword"] or {}).get("checks", []), (after["keyword"] or {}).get("checks", []))],
    ], "format_changes":[final["label"] for original, final in zip(before["format"]["checks"], after["format"]["checks"])
                         if original["pass"] != final["pass"]]}


@router.get("/approved-exports")
def list_exports(u=Depends(student)):
    with engine.connect() as db:
        return [dict(row) for row in query(db, "SELECT id,analysis,revision,title,template,created FROM approved_exports "
                                           "WHERE student=:owner ORDER BY created DESC,id", owner=u["id"]).mappings()]


@router.get("/approved-exports/{export_id}/pdf")
def historical_pdf(export_id: str, u=Depends(student)):
    with engine.connect() as db:
        row = query(db, "SELECT pdf FROM approved_exports WHERE id=:id AND student=:owner", id=export_id, owner=u["id"]).first()
    if not row:
        raise HTTPException(404, "Approved export unavailable.")
    return Response(base64.b64decode(row[0]), media_type="application/pdf",
                    headers={"Cache-Control": "private, no-store", "Content-Disposition": 'attachment; filename="tailored-resume.pdf"'})
