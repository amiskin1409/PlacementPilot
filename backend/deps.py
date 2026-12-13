"""Shared request dependencies used by the API and its route modules."""
import hashlib
import json
import time

from fastapi import Cookie, HTTPException
from sqlalchemy import text

from .db import engine
from .requirements_parser import normalize_target


def query(db, sql, **params):
    return db.execute(text(sql), params)


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def password_hash(value: str, salt: bytes) -> str:
    return hashlib.scrypt(value.encode(), salt=salt, n=16384, r=8, p=1).hex()


def owned_analysis(db, analysis_id: str, owner: str):
    row = query(
        db,
        "SELECT snapshot,revision FROM analyses WHERE id=:id AND student=:owner",
        id=analysis_id,
        owner=owner,
    ).first()
    if not row:
        raise HTTPException(404, "Analysis unavailable.")
    snapshot = json.loads(row.snapshot)
    snapshot["target"] = normalize_target(snapshot["target"])
    return snapshot, row.revision


def student(pp_session: str = Cookie(default="")):
    with engine.connect() as db:
        row = (
            query(
                db,
                "SELECT students.* FROM students JOIN sessions ON sessions.student=students.id "
                "WHERE token=:token AND expires>:now",
                token=digest(pp_session),
                now=int(time.time()),
            )
            .mappings()
            .first()
        )
    if not row:
        raise HTTPException(401, "Please sign in.")
    return dict(row)
