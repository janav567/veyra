from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.errors import AppError
from app.database.init_db import init_db
from app.main import create_app
from app.utils.paths import BACKEND_DIR, DEFAULT_SQLITE_PATH, resolve_database_url
from sqlalchemy import create_engine


def test_not_found_uses_consistent_error_shape(client: TestClient) -> None:
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "http_404"
    assert "message" in body["error"]


def test_app_error_handler_returns_consistent_shape() -> None:
    app = create_app()

    @app.get("/api/_test-error")
    def trigger_error() -> None:
        raise AppError("Sample failure", status_code=418, code="sample_error")

    with TestClient(app) as client:
        response = client.get("/api/_test-error")
    assert response.status_code == 418
    assert response.json() == {
        "error": {"code": "sample_error", "message": "Sample failure"}
    }


def test_settings_do_not_require_external_api_keys(monkeypatch) -> None:
    monkeypatch.delenv("CLOTHSY_API_KEY", raising=False)
    monkeypatch.delenv("VISION_API_KEY", raising=False)
    fresh = Settings()
    assert fresh.app_name
    assert fresh.database_url.startswith("sqlite:///")


def test_resolve_database_url_is_consistent() -> None:
    assert resolve_database_url(None) == f"sqlite:///{DEFAULT_SQLITE_PATH}"
    assert resolve_database_url("sqlite:///:memory:") == "sqlite:///:memory:"
    resolved = resolve_database_url("sqlite:///./data/veyra.db")
    assert resolved == f"sqlite:///{(BACKEND_DIR / 'data' / 'veyra.db').resolve()}"


def test_init_db_creates_sqlite_parent_directory(tmp_path) -> None:
    nested_db = tmp_path / "nested" / "dir" / "veyra.db"
    engine = create_engine(f"sqlite:///{nested_db}")
    init_db(engine)
    engine.dispose()
    assert nested_db.exists()
