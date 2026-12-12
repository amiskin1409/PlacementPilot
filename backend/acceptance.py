"""Run with python -m backend.acceptance. Uses a disposable database by default."""
import io
import os
import tempfile
from pathlib import Path

temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = os.getenv("PLACEMENT_TEST_DATABASE_URL") or "sqlite:///"+(Path(temp.name)/"test.db").as_posix()

from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from .db import engine
from .demo import seed, PASSWORD
from .evidence import DEMO_JD, evaluate, parse_target
from .main import app


def check(response):
    assert response.is_success, (response.status_code, response.text)
    return response.json()


def run():
    seed()
    a, b = TestClient(app), TestClient(app)
    resume = "Built a REST endpoint to list overdue library loans."
    assert a.get("/api/workspace").status_code == 401
    for client, name in [(a,"asha"),(b,"dev")]:
        check(client.post("/api/auth/login", json={"email":name+"@demo.local", "password":PASSWORD}))
    master = check(a.get("/api/workspace"))["profile"]
    t = check(a.post("/api/parse/target", json={"raw":DEMO_JD}))
    assert t["required"] == ["Java","SQL","REST APIs"] and set(t["preferred"])=={"Git","Spring Boot"}
    for client, choice in [(a,"confirmed"),(b,"learning")]:
        s = check(client.post("/api/analyses", json=dict(raw=DEMO_JD,title="Java Backend Internship",kind="Placement notice",
                  target={**t,"required":[*t["required"],"RESTful API"]})))
        url = "/api/analyses/"+s["id"]
        assert s["report"]["required_score"]==66.7 and s["report"]["preferred_score"]==25
        assert s["report"]["required"][-1]["points"]==0
        if client is a:
            for endpoint in (url,url+"/pdf"):
                assert b.get(endpoint).status_code==404
        if client is a:
            scenario = {"skills": {"REST APIs": "project"}, "comparison_role": "data-analyst"}
            assert b.post(url + "/simulate", json=scenario).status_code == 404
            before = check(a.get(url))
            current = check(a.get(url + "/insights"))
            projected = check(a.post(url + "/simulate", json=scenario))
            assert projected["current"] == current["readiness"] < projected["projected"] <= 100
            assert "comparison" in projected and "REST APIs" not in projected["remaining"]
            assert check(a.get(url)) == before
            assert a.post(url + "/simulate", json={"skills": {"unrelated": "project"}}).status_code == 422
        payload=dict(action="decision",revision=0,key="REST APIs",kind=choice,detail=resume if client is a else "")
        assert (b if client is a else a).patch(url,json=payload).status_code==404
        s = check(client.patch(url,json=payload))
        assert client.patch(url,json=payload).status_code==409
        assert s["report"]["required_score"]==(100 if client is a else 66.7)
        assert check(client.get(url))["decisions"]["REST APIs"]["kind"]==choice
        def pdf_text():
            response=client.get(url+"/pdf")
            assert response.status_code==200
            return " ".join(page.extract_text() for page in PdfReader(io.BytesIO(response.content)).pages)
        assert resume not in pdf_text()
        if client is a:
            check(client.patch(url,json=dict(action="approval",key="fact:REST APIs",revision=1,enabled=True)))
            assert resume in pdf_text()
        else:
            assert not s["proposals"]
        assert check(client.get("/api/workspace"))["profile"]["raw"]==s["original"]
    assert check(a.get("/api/workspace"))["profile"]==master
    empty=parse_target("We value curiosity and ownership.")
    s=check(a.post("/api/analyses", json=dict(raw="Communication and collaboration",title="Reviewed notice",kind="Placement notice",target=empty)))
    assert s["report"]["required_score"] is None
    assert evaluate("Java",dict(sections={"projects":["Built a Spring Boot tool for my library."]},decisions={}))["points"]==0
    blank=io.BytesIO()
    writer=PdfWriter()
    writer.add_blank_page(300,300)
    writer.write(blank)
    assert a.post("/api/upload",files={"file":("scan.pdf",blank.getvalue())}).status_code==422
    assert a.post("/api/upload",files={"file":("file.exe",b"x")}).status_code==415
    doc=Document()
    doc.add_paragraph("Projects")
    doc.add_paragraph("Built a Java tool for my library.")
    buf=io.BytesIO()
    doc.save(buf)
    parsed=check(a.post("/api/upload",files={"file":("cv.docx",buf.getvalue())}))
    assert parsed["sections"]["projects"]==["Built a Java tool for my library."]
    buf=io.BytesIO()
    c=canvas.Canvas(buf)
    c.drawString(36,720,"Sample Resume")
    c.save()
    assert "Sample Resume" in check(a.post("/api/upload",files={"file":("cv.pdf",buf.getvalue())}))["raw"]
    buf = io.BytesIO()
    columns = canvas.Canvas(buf)
    for x, y, line in [(36, 720, "Technical skills"), (310, 720, "Projects"),
                       (36, 700, "Python"), (310, 700, "Campus tracker"),
                       (36, 680, "SQL"), (310, 680, "Built a Python tracker for a library.")]:
        columns.drawString(x, y, line)
    columns.save()
    parsed = check(a.post("/api/upload", files={"file": ("columns.pdf", buf.getvalue())}))
    assert parsed["sections"]["skills"] == ["Python", "SQL"]
    assert parsed["sections"]["projects"] == ["Campus tracker", "Built a Python tracker for a library."]
    # A narrow left sidebar starts lower than the main column. The PDF stream
    # interleaves them and the centered name sits above both.
    buf = io.BytesIO()
    columns = canvas.Canvas(buf)
    for x, y, line in [(240, 770, "Synthetic Applicant"), (196, 730, "Projects"),
                       (32, 704, "Technical Skills"), (196, 700, "Campus tracker"),
                       (32, 682, "SQL"), (196, 680, "Built a Python tracker for a library."),
                       (32, 658, "Git")]:
        columns.drawString(x, y, line)
    columns.save()
    parsed = check(a.post("/api/upload", files={"file": ("sidebar.pdf", buf.getvalue())}))
    assert parsed["sections"]["header"] == ["Synthetic Applicant"]
    assert parsed["sections"]["summary"] == []
    assert parsed["sections"]["skills"] == ["SQL", "Git"]
    assert parsed["sections"]["projects"] == ["Campus tracker", "Built a Python tracker for a library."]
    free_form = check(a.post("/api/parse/target", json={"raw": "Python is required, but Docker is a plus."}))
    assert free_form["required"] == ["Python"] and free_form["preferred"] == ["Docker"]
    if os.environ.get("PLACEMENT_TEST_WINDOWS_OCR") == "1":
        from PIL import Image, ImageDraw, ImageFont
        from reportlab.lib.utils import ImageReader
        image = Image.new("RGB", (1000, 1000), "white")
        ImageDraw.Draw(image).multiline_text((60, 60), "Projects\nCampus library tracker\nBuilt a Python dashboard for students.",
                                             fill="black", font=ImageFont.truetype("arial.ttf", 42), spacing=25)
        buf = io.BytesIO()
        mixed = canvas.Canvas(buf, pagesize=(500, 500))
        mixed.drawString(30, 470, "Technical Skills: SQL")
        mixed.showPage()
        mixed.drawImage(ImageReader(image), 0, 0, 500, 500)
        mixed.save()
        parsed = check(a.post("/api/upload", files={"file": ("mixed.pdf", buf.getvalue())}))
        assert parsed["sections"]["skills"] == ["SQL"]
        assert any("Python dashboard" in line for line in parsed["sections"]["projects"])
    plain = check(a.post("/api/upload", files={"file": ("cv.txt", b"Skills: Python")}))
    assert plain["sections"]["skills"] == ["Python"]
    for client in (a,b):
        check(client.post("/api/logout"))
        assert client.get("/api/workspace").status_code==401
    print("PASS: two students, deduplication, three evidence states, separate scores, decisions, approval, selectable PDF, master preservation, isolation, conflicts, uploads, no required skills and logout.")


if __name__=="__main__":
    try:
        run()
    finally:
        engine.dispose()
        temp.cleanup()
