import base64
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.schemas.try_on_api import AI_TRYON_PREVIEW_LABEL

_JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
_PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def test_full_sample_journey_without_api_keys_or_credits(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Exercise profile -> upload -> confirm -> evaluate -> rank/compare -> mock try-on."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("CLOTHSY_API_KEY", raising=False)
    monkeypatch.setenv("MOCK_TRYON", "true")
    monkeypatch.setenv("TRYON_STORAGE_DIR", str(tmp_path))

    # 1. Browser-only profile (not stored in SQLite)
    inline_profile = {
        "measurements_cm": {"chest_cm": 96.0, "waist_cm": 82.0, "shoulder_cm": 42.0},
        "budget_max_inr": "2500.00",
        "rental_budget_max_inr": "900.00",
        "one_handed_dressing": True,
        "limited_grip": True,
        "limited_overhead_reach": False,
        "implanted_device": "unknown",
    }

    # 2. Upload photo -> manual fallback when GEMINI_API_KEY is unset
    analysis_resp = client.post(
        "/api/analysis/garment",
        json={
            "image_base64": _b64(_JPEG_BYTES),
            "mime_type": "image/jpeg",
            "filename": "shirt.jpg",
        },
    )
    assert analysis_resp.status_code == 200
    analysis = analysis_resp.json()
    assert analysis["manual_entry_required"] is True
    assert analysis["estimated_measurements_cm"] is None
    assert analysis["user_confirmed"] is False

    # 3. User edits & confirms fields + enters measurements, then runs J2 evaluation
    eval_resp = client.post(
        "/api/evaluate",
        json={
            "profile": inline_profile,
            "garment": {
                "name": "Pre-owned Cotton Shirt",
                "category": "shirt",
                "colour": "ivory",
                "measurements_cm": {
                    "M": {"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 44.0}
                },
                "stretch": "none",
                "closure_type": "buttons",
                "closure_position": "front",
                "opening_type": "full_front",
                "neckline_type": "collar",
                "user_confirmed": True,
            },
            "listing": {
                "channel": "resale",
                "route": "preowned",
                "purchase_price_inr": "1299.00",
                "size_label": "M",
                "alterations_allowed": True,
            },
        },
    )
    assert eval_resp.status_code == 200
    ev = eval_resp.json()
    assert ev["size_status"] == "fits"
    assert ev["dressing_status"] == "needs_change"
    assert ev["budget_status"] == "within"
    assert len(ev["suggested_alterations"]) == 1
    assert "magnet" not in ev["suggested_alterations"][0]["title"].lower()

    # 4. Compare / Rank using sample fixtures
    rank_resp = client.post(
        "/api/recommendations/rank",
        json={
            "profile": inline_profile,
            "reference": {
                "category": "shirt",
                "colour": "ivory",
                "neckline_type": "collar",
            },
            "limit": 10,
        },
    )
    assert rank_resp.status_code == 200
    ranked = rank_resp.json()
    assert ranked["using_sample_fixtures"] is True
    assert len(ranked["recommendations"]) >= 3
    assert len(ranked["excluded"]) >= 1
    assert "only valid if the change is hidden" in ranked["alteration_preview_notice"]

    # 5. Click-triggered try-on in MOCK_TRYON mode (0 credits)
    cfg_resp = client.get("/api/try-on/config", headers={"X-Visitor-Id": "sample-user"})
    assert cfg_resp.status_code == 200
    assert cfg_resp.json()["mock_mode"] is True

    tryon_resp = client.post(
        "/api/try-on",
        headers={"X-Visitor-Id": "sample-user"},
        json={
            "person_image_base64": _b64(_JPEG_BYTES),
            "person_mime_type": "image/jpeg",
            "garment_image_base64": _b64(_PNG_BYTES),
            "garment_mime_type": "image/png",
            "title": ranked["recommendations"][0]["garment"]["name"],
            "consent_confirmed": True,
            "adult_confirmation": True,
        },
    )
    assert tryon_resp.status_code == 200
    tryon_data = tryon_resp.json()
    assert tryon_data["is_mock"] is True
    assert tryon_data["ai_label"] == AI_TRYON_PREVIEW_LABEL


def test_secrets_never_reach_api_responses_or_frontend_bundle(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    gemini_secret = "AIza_TEST_SECRET_DO_NOT_LEAK"
    clothsy_secret = "clothsy_live_TEST_SECRET_DO_NOT_LEAK"
    monkeypatch.setenv("GEMINI_API_KEY", gemini_secret)
    monkeypatch.setenv("CLOTHSY_API_KEY", clothsy_secret)
    monkeypatch.setenv("MOCK_TRYON", "true")
    monkeypatch.setenv("TRYON_STORAGE_DIR", str(tmp_path))

    responses = [
        client.get("/api/health").text,
        client.get("/api/try-on/config").text,
        client.post(
            "/api/try-on",
            json={
                "person_image_base64": _b64(_JPEG_BYTES),
                "person_mime_type": "image/jpeg",
                "garment_image_base64": _b64(_PNG_BYTES),
                "garment_mime_type": "image/png",
                "title": "Sample Shirt",
                "consent_confirmed": True,
                "adult_confirmation": True,
            },
        ).text,
    ]
    for body in responses:
        assert gemini_secret not in body
        assert clothsy_secret not in body

    # Also verify no secret env var names or key patterns appear in built frontend assets
    frontend_src = Path(__file__).resolve().parents[2] / "frontend" / "src"
    for js_file in frontend_src.rglob("*.js*"):
        content = js_file.read_text(encoding="utf-8")
        assert "GEMINI_API_KEY" not in content
        assert "CLOTHSY_API_KEY" not in content
        assert "clothsy_live_" not in content
