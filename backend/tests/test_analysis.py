import base64
import json
from typing import Any

from fastapi.testclient import TestClient
import httpx
import pytest

from app.core.errors import AppError
from app.features.analysis.service import analyze_garment_image
from app.models.enums import (
    ClosureType,
    GarmentCategory,
    NecklineType,
    OpeningType,
    StretchLevel,
    UncertaintyLevel,
)
from app.schemas.analysis import MAX_GARMENT_IMAGE_BYTES

# Minimal valid magic-byte headers
_JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
_PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _gemini_payload(obj: dict[str, Any]) -> dict[str, Any]:
    return {
        "candidates": [
            {
                "content": {
                    "parts": [{"text": json.dumps(obj)}],
                }
            }
        ]
    }


def _mock_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_analyze_jpeg_success_uses_env_key_and_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-secret-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["api_key_header"] = request.headers.get("x-goog-api-key")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json=_gemini_payload(
                {
                    "opening_type": "full_front",
                    "closure_type": "buttons",
                    "neckline_type": "collar",
                    "stretch": "none",
                    "field_confidence": {
                        "opening_type": 0.96,
                        "closure_type": 0.94,
                        "neckline_type": 0.91,
                        "stretch": 0.72,
                    },
                    # Even if model tried to include measurements, service ignores them
                    "estimated_measurements_cm": {"chest_cm": 106.0},
                }
            ),
        )

    result = analyze_garment_image(
        image_base64=_b64(_JPEG_BYTES),
        mime_type="image/jpeg",
        filename="shirt.jpg",
        http_client=_mock_client(handler),
    )

    assert "/models/gemini-2.5-flash:generateContent" in captured["url"]
    assert captured["api_key_header"] == "test-secret-key"
    assert "test-secret-key" not in captured["url"]
    assert captured["body"]["generationConfig"]["responseMimeType"] == "application/json"
    inline = captured["body"]["contents"][0]["parts"][1]["inline_data"]
    assert inline["mime_type"] == "image/jpeg"
    assert inline["data"] == _b64(_JPEG_BYTES)

    assert result.analysis_source == "gemini"
    assert result.manual_entry_required is False
    assert result.model_name == "gemini-2.5-flash"
    assert result.opening_type == OpeningType.FULL_FRONT
    assert result.closure_type == ClosureType.BUTTONS
    assert result.neckline_type == NecklineType.COLLAR
    assert result.stretch == StretchLevel.NONE
    assert result.field_confidence == {
        "opening_type": 0.96,
        "closure_type": 0.94,
        "neckline_type": 0.91,
        "stretch": 0.72,
    }
    assert result.estimated_measurements_cm is None
    assert result.user_confirmed is False
    assert result.missing_information == []
    assert result.uncertainty == UncertaintyLevel.LOW


def test_analyze_png_data_url_and_low_confidence_becomes_unknown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-pro")

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_gemini_payload(
                {
                    "opening_type": "pullover",
                    "closure_type": None,
                    "neckline_type": "crew",
                    "stretch": "high",  # low confidence -> coerced to None
                    "field_confidence": {
                        "opening_type": 0.85,
                        "closure_type": 0.2,
                        "neckline_type": 0.8,
                        "stretch": 0.35,
                    },
                }
            ),
        )

    data_url = f"data:image/png;base64,{_b64(_PNG_BYTES)}"
    result = analyze_garment_image(
        image_base64=data_url,
        mime_type="image/png",
        http_client=_mock_client(handler),
    )

    assert result.analysis_source == "gemini"
    assert result.model_name == "gemini-2.5-pro"
    assert result.opening_type == OpeningType.PULLOVER
    assert result.closure_type is None
    assert result.neckline_type == NecklineType.CREW
    assert result.stretch is None  # coerced due to confidence < 0.5
    assert result.field_confidence["stretch"] == 0.35
    assert set(result.missing_information) == {"closure_type", "stretch"}
    assert result.uncertainty == UncertaintyLevel.MEDIUM


def test_analyze_missing_api_key_returns_manual_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = analyze_garment_image(
        image_base64=_b64(_JPEG_BYTES),
        mime_type="image/jpeg",
        filename="photo.jpg",
    )

    assert result.analysis_source == "manual_fallback"
    assert result.manual_entry_required is True
    assert "GEMINI_API_KEY" in (result.fallback_reason or "")
    assert result.opening_type is None
    assert result.closure_type is None
    assert result.neckline_type is None
    assert result.stretch is None
    assert result.estimated_measurements_cm is None
    assert result.user_confirmed is False
    assert result.uncertainty == UncertaintyLevel.HIGH
    assert set(result.missing_information) == {
        "opening_type",
        "closure_type",
        "neckline_type",
        "stretch",
    }


def test_analyze_gemini_errors_fall_back_gracefully(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    # 1. Upstream HTTP 500 (retries exhausted -> manual fallback)
    sleeps_500: list[float] = []
    r_500 = analyze_garment_image(
        image_base64=_b64(_JPEG_BYTES),
        mime_type="image/jpeg",
        http_client=_mock_client(lambda _: httpx.Response(500, text="Server error")),
        sleep_fn=sleeps_500.append,
    )
    assert r_500.analysis_source == "manual_fallback"
    assert r_500.manual_entry_required is True
    assert "500" in (r_500.fallback_reason or "")
    assert sleeps_500 == [1.0, 2.0]

    # 2. Network / timeout error (retries exhausted -> manual fallback)
    def raise_timeout(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    sleeps_timeout: list[float] = []
    r_timeout = analyze_garment_image(
        image_base64=_b64(_JPEG_BYTES),
        mime_type="image/jpeg",
        http_client=_mock_client(raise_timeout),
        sleep_fn=sleeps_timeout.append,
    )
    assert r_timeout.analysis_source == "manual_fallback"
    assert r_timeout.manual_entry_required is True
    assert sleeps_timeout == [1.0, 2.0]

    # 3. Non-JSON response body
    r_non_json = analyze_garment_image(
        image_base64=_b64(_JPEG_BYTES),
        mime_type="image/jpeg",
        http_client=_mock_client(lambda _: httpx.Response(200, text="not json")),
    )
    assert r_non_json.analysis_source == "manual_fallback"
    assert r_non_json.manual_entry_required is True

    # 4. Schema mismatch (invalid enum value)
    r_bad_enum = analyze_garment_image(
        image_base64=_b64(_JPEG_BYTES),
        mime_type="image/jpeg",
        http_client=_mock_client(
            lambda _: httpx.Response(
                200,
                json=_gemini_payload(
                    {
                        "opening_type": "magic_portal",
                        "closure_type": "buttons",
                        "neckline_type": "collar",
                        "stretch": "none",
                        "field_confidence": {"opening_type": 0.9},
                    }
                ),
            )
        ),
    )
    assert r_bad_enum.analysis_source == "manual_fallback"
    assert r_bad_enum.manual_entry_required is True

    # 5. Out-of-bounds confidence (> 1.0)
    r_bad_conf = analyze_garment_image(
        image_base64=_b64(_JPEG_BYTES),
        mime_type="image/jpeg",
        http_client=_mock_client(
            lambda _: httpx.Response(
                200,
                json=_gemini_payload(
                    {
                        "opening_type": "full_front",
                        "closure_type": "buttons",
                        "neckline_type": "collar",
                        "stretch": "none",
                        "field_confidence": {"opening_type": 1.8},
                    }
                ),
            )
        ),
    )
    assert r_bad_conf.analysis_source == "manual_fallback"
    assert r_bad_conf.manual_entry_required is True


def test_image_validation_rejects_bad_bytes_mime_and_oversize() -> None:
    # Invalid base64
    with pytest.raises(AppError) as exc:
        analyze_garment_image(image_base64="%%%not-base64%%%", mime_type="image/jpeg")
    assert exc.value.status_code == 400
    assert exc.value.code == "invalid_image"

    # Empty decoded bytes
    with pytest.raises(AppError) as exc:
        analyze_garment_image(image_base64="", mime_type="image/jpeg")
    assert exc.value.status_code == 400

    # Magic bytes mismatch (PNG sent as JPEG)
    with pytest.raises(AppError) as exc:
        analyze_garment_image(image_base64=_b64(_PNG_BYTES), mime_type="image/jpeg")
    assert exc.value.status_code == 400
    assert exc.value.code == "invalid_image_type"

    # Data URL header mismatch
    with pytest.raises(AppError) as exc:
        analyze_garment_image(
            image_base64=f"data:image/png;base64,{_b64(_PNG_BYTES)}",
            mime_type="image/jpeg",
        )
    assert exc.value.status_code == 400
    assert exc.value.code == "invalid_image_type"

    # Oversize (> 4 MB)
    too_big = _JPEG_BYTES + b"\x00" * (MAX_GARMENT_IMAGE_BYTES - len(_JPEG_BYTES) + 1)
    with pytest.raises(AppError) as exc:
        analyze_garment_image(image_base64=_b64(too_big), mime_type="image/jpeg")
    assert exc.value.status_code == 413
    assert exc.value.code == "image_too_large"


def test_image_exact_4mb_boundary_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    exact_4mb = _JPEG_BYTES + b"\x00" * (MAX_GARMENT_IMAGE_BYTES - len(_JPEG_BYTES))
    result = analyze_garment_image(image_base64=_b64(exact_4mb), mime_type="image/jpeg")
    assert result.analysis_source == "manual_fallback"


def test_analysis_endpoint_with_mocked_gemini(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")

    class _FakeResponse:
        status_code = 200

        def json(self):
            return _gemini_payload(
                {
                    "opening_type": "wrap",
                    "closure_type": "tie_wrap",
                    "neckline_type": "wrap",
                    "stretch": "low",
                    "field_confidence": {
                        "opening_type": 0.91,
                        "closure_type": 0.88,
                        "neckline_type": 0.9,
                        "stretch": 0.65,
                    },
                }
            )

    class _FakeClient:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def post(self, _url, json=None, headers=None):
            assert headers["x-goog-api-key"] == "test-key"
            assert json is not None
            return _FakeResponse()

    monkeypatch.setattr("app.features.analysis.service.httpx.Client", _FakeClient)

    resp = client.post(
        "/api/analysis/garment",
        json={
            "image_base64": _b64(_PNG_BYTES),
            "mime_type": "image/png",
            "filename": "wrap-top.png",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["analysis_source"] == "gemini"
    assert data["opening_type"] == "wrap"
    assert data["closure_type"] == "tie_wrap"
    assert data["neckline_type"] == "wrap"
    assert data["stretch"] == "low"
    assert data["estimated_measurements_cm"] is None
    assert data["user_confirmed"] is False

    # Unsupported MIME type rejected via schema validation (422)
    bad_mime = client.post(
        "/api/analysis/garment",
        json={"image_base64": _b64(_PNG_BYTES), "mime_type": "image/webp"},
    )
    assert bad_mime.status_code == 422
    assert bad_mime.json()["error"]["code"] == "validation_error"


def test_analyze_detects_category_and_colour_with_low_confidence_coercion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_gemini_payload(
                {
                    "category": "jacket",
                    "colour": "  Forest Green ",
                    "opening_type": "full_front",
                    "closure_type": "zipper",
                    "neckline_type": "collar",
                    "stretch": "none",
                    "field_confidence": {
                        "category": 0.93,
                        "colour": 0.3,  # low confidence -> coerced to None
                        "opening_type": 0.95,
                        "closure_type": 0.92,
                        "neckline_type": 0.89,
                        "stretch": 0.81,
                    },
                }
            ),
        )

    result = analyze_garment_image(
        image_base64=_b64(_JPEG_BYTES),
        mime_type="image/jpeg",
        http_client=_mock_client(handler),
    )
    assert result.analysis_source == "gemini"
    assert result.category == GarmentCategory.JACKET
    assert result.colour is None  # coerced due to confidence < 0.5
    assert result.field_confidence["category"] == 0.93
    assert result.field_confidence["colour"] == 0.3
    assert "colour" in result.missing_information
    assert result.estimated_measurements_cm is None
    assert result.user_confirmed is False


def test_analyze_retries_on_503_and_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")
    attempts = 0
    sleeps: list[float] = []

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return httpx.Response(503, json={"error": {"message": "ServiceUnavailable"}})
        return httpx.Response(
            200,
            json=_gemini_payload(
                {
                    "category": "shirt",
                    "colour": "Ivory",
                    "opening_type": "full_front",
                    "closure_type": "buttons",
                    "neckline_type": "collar",
                    "stretch": "none",
                    "field_confidence": {
                        "category": 0.95,
                        "colour": 0.88,
                        "opening_type": 0.96,
                        "closure_type": 0.94,
                        "neckline_type": 0.91,
                        "stretch": 0.78,
                    },
                }
            ),
        )

    result = analyze_garment_image(
        image_base64=_b64(_JPEG_BYTES),
        mime_type="image/jpeg",
        http_client=_mock_client(handler),
        sleep_fn=sleeps.append,
    )
    assert attempts == 3
    assert sleeps == [1.0, 2.0]
    assert result.analysis_source == "gemini"
    assert result.category == GarmentCategory.SHIRT
    assert result.colour == "ivory"
    assert result.missing_information == []
    assert result.uncertainty == UncertaintyLevel.LOW
