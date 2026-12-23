from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DATA_DIR = BACKEND_DIR / "data"
DEFAULT_SQLITE_PATH = DEFAULT_DATA_DIR / "veyra.db"


def resolve_database_url(raw_url: str | None) -> str:
    """Resolve DATABASE_URL consistently relative to the backend directory.

    Prevents duplicate SQLite files when uvicorn is launched from different
    working directories (e.g., repo root vs backend/).
    """
    if not raw_url or not raw_url.strip():
        return f"sqlite:///{DEFAULT_SQLITE_PATH}"

    url = raw_url.strip()
    if url == "sqlite:///:memory:":
        return url

    prefix = "sqlite:///"
    if url.startswith(prefix) and not url.startswith("sqlite:////"):
        relative_part = url[len(prefix) :]
        resolved = (BACKEND_DIR / relative_part).resolve()
        return f"sqlite:///{resolved}"

    return url
