from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def test_one_host_spa_serving_and_api_404_preservation(tmp_path: Path) -> None:
    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body><div id='root'>VEYRA SPA</div></body></html>",
        encoding="utf-8",
    )
    (assets_dir / "app.js").write_text("console.log('veyra');", encoding="utf-8")

    app = create_app(frontend_dist_dir=dist_dir)
    with TestClient(app) as client:
        # Root and client routes (including refresh) return index.html
        for route in ("/", "/discover", "/profile", "/compare", "/try-on", "/shop"):
            resp = client.get(route)
            assert resp.status_code == 200
            assert "VEYRA SPA" in resp.text

        # Built static asset served directly
        asset_resp = client.get("/assets/app.js")
        assert asset_resp.status_code == 200
        assert "console.log('veyra')" in asset_resp.text

        # API routes still work and unknown /api/* routes still return JSON 404
        health = client.get("/api/health")
        assert health.status_code == 200
        missing_api = client.get("/api/does-not-exist")
        assert missing_api.status_code == 404
        assert missing_api.json()["error"]["code"] == "http_404"
