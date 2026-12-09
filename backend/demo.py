"""Seed synthetic profiles in the local demonstration database."""
import json
import secrets
import uuid

from .db import engine, migrate
from .evidence import DEMO_RESUMES, resume_sections
from .main import password_hash, query

PASSWORD = "DemoPlacement123!"


def seed():
    migrate()
    with engine.begin() as db:
        for name, raw in zip(("asha", "dev"), DEMO_RESUMES):
            email = name + "@demo.local"
            if query(db, "SELECT id FROM students WHERE email=:email", email=email).first():
                continue
            salt = secrets.token_bytes(16)
            query(db, "INSERT INTO students VALUES (:id,:email,:pw,:profile)", id=str(uuid.uuid4()), email=email,
                  pw=salt.hex()+"."+password_hash(PASSWORD, salt),
                  profile=json.dumps(dict(raw=raw, sections=resume_sections(raw))))
    print("Local demo accounts ready: asha@demo.local and dev@demo.local")


if __name__ == "__main__":
    seed()
