import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, event, text

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///" + (Path(__file__).resolve().parent.parent / "placement-local.db").as_posix()))


if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys = ON")


MIGRATIONS = Path(__file__).with_name("migrations")


def migrate():
    with engine.begin() as db:
        if db.dialect.name == "sqlite":
            # Start a real SQLite transaction before DDL, including on legacy drivers.
            db.exec_driver_sql("BEGIN IMMEDIATE")
        elif db.dialect.name == "postgresql":
            db.execute(text("SELECT pg_advisory_xact_lock(1479625081)"))
        db.execute(text("CREATE TABLE IF NOT EXISTS migrations (name VARCHAR(128) PRIMARY KEY)"))
        for path in sorted(MIGRATIONS.glob("*.sql")):
            if db.execute(text("SELECT name FROM migrations WHERE name=:name"), {"name": path.name}).first():
                continue
            for statement in path.read_text(encoding="utf-8-sig").split(";"):
                if statement.strip():
                    db.execute(text(statement))
            db.execute(text("INSERT INTO migrations VALUES (:name)"), {"name": path.name})


if __name__ == "__main__":
    migrate()
