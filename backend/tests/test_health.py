from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.database import get_db


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "service" in payload
    assert "version" in payload
    assert "environment" in payload


def test_database_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/health/db")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "connected",
        "dialect": "sqlite",
    }


def test_database_health_failure_returns_consistent_error(client: TestClient) -> None:
    class BrokenSession:
        def execute(self, _query):
            raise RuntimeError("Simulated DB outage")

    def broken_get_db():
        yield BrokenSession()

    client.app.dependency_overrides[get_db] = broken_get_db
    response = client.get("/api/health/db")
    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "database_unavailable"
    assert "message" in body["error"]


def test_sqlite_foreign_keys_enabled(test_db_engine: Engine) -> None:
    with test_db_engine.connect() as conn:
        result = conn.execute(text("PRAGMA foreign_keys")).scalar()
    assert result == 1


def test_swagger_docs_and_openapi(client: TestClient) -> None:
    docs = client.get("/docs")
    assert docs.status_code == 200

    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    assert "/api/health" in paths
    assert "/api/health/db" in paths


def test_cors_allowlist(client: TestClient) -> None:
    allowed = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    blocked = client.get("/api/health", headers={"Origin": "http://evil.example.com"})
    assert "access-control-allow-origin" not in blocked.headers
