"""Serve the compiled React client and private API from one origin."""
from pathlib import Path

from fastapi.staticfiles import StaticFiles

from .db import migrate
from .main import app

migrate()
dist = Path(__file__).resolve().parent.parent / "dist"
app.mount("/", StaticFiles(directory=dist, html=True), name="client")
