"""Serve the compiled React client and private API from one origin."""
import os
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .db import migrate
from .main import app

hosted = os.getenv("PLACEMENTPILOT_HOSTED", "").lower() == "true"
if hosted:
    if os.getenv("COOKIE_SECURE", "").lower() != "true":
        raise RuntimeError("Hosted mode requires COOKIE_SECURE=true and HTTPS")
    if not os.getenv("DATABASE_URL", "").startswith("postgresql+psycopg://"):
        raise RuntimeError("Hosted mode requires a postgresql+psycopg:// DATABASE_URL")

migrate()
dist = Path(__file__).resolve().parent.parent / "dist"

if hosted:
    @app.get("/", include_in_schema=False)
    def welcome():
        return FileResponse(dist / "welcome.html")


app.mount("/", StaticFiles(directory=dist, html=True), name="client")
