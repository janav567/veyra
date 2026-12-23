from datetime import datetime, timezone
import logging
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import Base, engine as default_engine

logger = logging.getLogger("veyra.database")

CURRENT_SCHEMA_VERSION = "2026_12_t4_shared_schemas"


def _ensure_sqlite_directory(database_url: str) -> None:
    """Create the parent directory for file-backed SQLite databases if missing."""
    if not database_url.startswith("sqlite:///"):
        return
    if database_url == "sqlite:///:memory:":
        return

    file_path = database_url.removeprefix("sqlite:///")
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)


def _record_schema_version(active_engine: Engine, version: str) -> None:
    """Idempotently record the applied schema version without touching user data."""
    with active_engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS schema_versions (
                    version TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL
                )
                """
            )
        )
        existing = conn.execute(
            text("SELECT version FROM schema_versions WHERE version = :version"),
            {"version": version},
        ).scalar()
        if existing is None:
            conn.execute(
                text(
                    "INSERT INTO schema_versions (version, applied_at) "
                    "VALUES (:version, :applied_at)"
                ),
                {
                    "version": version,
                    "applied_at": datetime.now(timezone.utc).isoformat(),
                },
            )
            logger.info("Recorded schema version %s", version)


def init_db(target_engine: Engine | None = None) -> None:
    """Safely initialise the SQLite schema without dropping existing data.

    Strategy for hackathon/T4:
    - Idempotent `Base.metadata.create_all` creates any missing tables.
    - `schema_versions` records applied revisions cleanly.
    - For breaking column changes in future tasks, adopt Alembic migrations
      instead of destructive drops.
    """
    active_engine = target_engine or default_engine
    if target_engine is None:
        _ensure_sqlite_directory(settings.database_url)
    else:
        _ensure_sqlite_directory(str(active_engine.url))

    # Importing models ensures all shared ORM tables attach to Base.metadata
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=active_engine)
    _record_schema_version(active_engine, CURRENT_SCHEMA_VERSION)
    with active_engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    logger.info("Database initialised (%s)", active_engine.dialect.name)


def get_applied_schema_versions(db: Session) -> list[str]:
    """Return applied schema version identifiers ordered chronologically."""
    rows = db.execute(
        text("SELECT version FROM schema_versions ORDER BY applied_at ASC")
    ).fetchall()
    return [row[0] for row in rows]


def check_database_connection(db: Session) -> dict[str, str]:
    """Verify active database connectivity with a lightweight query."""
    db.execute(text("SELECT 1"))
    dialect = db.get_bind().dialect.name
    return {"database": "connected", "dialect": dialect}
