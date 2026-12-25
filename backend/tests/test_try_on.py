import base64
import json
import logging
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
import httpx
import pytest

from app.core.errors import AppError
from app.features.try_on.service import (
    FRIENDLY_ERROR_MESSAGES,
    compute_cache_key,
    run_tryon,
)
from app.models.enums import TryOnStatus
from app.schemas.try_on_api import AI_TRYON_PREVIEW_LABEL

_JPEG_A = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00PERSONA\xff\xd9"
_JPEG_B = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00PERSONB\xff\xd9"
_PNG_A = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01GARMENTA"
_PNG_B = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01GARMENTB"
_FAKE_RESULT_BYTES = b"\xff\xd8\xff\xe0FAKE_XMP_compositeWithTrainedAlgorithmicMedia\xff\xd9"


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _configure_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    *,
    mock_mode: bool = False,
    api_key: str | None = "clothsy_test_secret_123",
    daily_limit: int = 20,
    visitor_limit: int = 5,
    poll_interval: float = 2.5,
    poll_timeout: float = 10.0,
) -> None:
    monkeypatch.setenv("TRYON_STORAGE_DIR", str(tmp_path))
    monkeypatch.setenv("MOCK_TRYON", "true" if mock_mode else "false")
    if api_key is None:
        monkeypatch.delenv("CLOTHSY_API_KEY", raising=False)
    else:
        monkeypatch.setenv("CLOTHSY_API_KEY", api_key)
    monkeypatch.setenv("CLOTHSY_API_BASE_URL", "https://api.clothsyai.fabricvton.com/api/v1")
    monkeypatch.setenv("CLOTHSY_POLL_INTERVAL_SECONDS", str(poll_interval))
    monkeypatch.setenv("CLOTHSY_POLL_TIMEOUT_SECONDS", str(poll_timeout))
    monkeypatch.setenv("TRYON_DAILY_LIMIT", str(daily_limit))
    monkeypatch.setenv("TRYON_VISITOR_DAILY_LIMIT", str(visitor_limit))


def _mock_clothsy_client(
    *,
    poll_sequence: list[dict[str, Any]] | None = None,
    create_status: int = 202,
    create_body: dict[str, Any] | None = None,
    upload_error: tuple[int, dict[str, Any]] | None = None,
    result_bytes: bytes = _FAKE_RESULT_BYTES,
    calls_log: list[dict[str, Any]] | None = None,
) -> httpx.Client:
    polls = list(
        poll_sequence
        or [
            {"id": "job-clothsy-1", "status": "pending", "resultUrl": None},
            {
                "id": "job-clothsy-1",
                "status": "success",
                "resultUrl": "https://cdn.clothsy.test/result-1.jpg",
            },
        ]
    )
    upload_counter = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal upload_counter
        if calls_log is not None:
            calls_log.append(
                {
                    "method": request.method,
                    "url": str(request.url),
                    "auth": request.headers.get("Authorization"),
                    "idempotency_key": request.headers.get("Idempotency-Key"),
                    "body": request.content.decode("utf-8", errors="ignore")
                    if request.headers.get("Content-Type", "").startswith("application/json")
                    else None,
                }
            )

        if request.method == "POST" and request.url.path.endswith("/api/v1/images"):
            if upload_error is not None:
                return httpx.Response(upload_error[0], json=upload_error[1])
            upload_counter += 1
            return httpx.Response(
                201,
                json={"id": f"img_{upload_counter}", "expiresAt": "2026-12-25T00:00:00Z"},
            )

        if request.method == "POST" and request.url.path.endswith("/api/v1/tryons"):
            if create_status not in (200, 201, 202):
                return httpx.Response(create_status, json=create_body or {})
            return httpx.Response(
                create_status,
                json=create_body or {"id": "job-clothsy-1", "status": "pending"},
            )

        if request.method == "GET" and "/api/v1/tryons/" in request.url.path:
            payload = polls.pop(0) if len(polls) > 1 else polls[0]
            return httpx.Response(200, json=payload)

        if request.method == "GET" and request.url.host == "cdn.clothsy.test":
            return httpx.Response(
                200,
                content=result_bytes,
                headers={"Content-Type": "image/jpeg"},
            )

        return httpx.Response(404, json={"error": "not found", "code": "NOT_FOUND"})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_mock_mode_returns_labelled_preview_without_key_or_quota(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _configure_env(monkeypatch, tmp_path, mock_mode=True, api_key=None, daily_limit=0)

    res = run_tryon(
        person_image_base64=_b64(_JPEG_A),
        person_mime_type="image/jpeg",
        garment_image_base64=_b64(_PNG_A),
        garment_mime_type="image/png",
        title="Relaxed Linen Shirt",
        consent_confirmed=True,
        adult_confirmation=True,
        visitor_id="v1",
    )

    assert res.status == TryOnStatus.COMPLETED
    assert res.is_mock is True
    assert res.cached is False
    assert res.ai_label == AI_TRYON_PREVIEW_LABEL
    assert res.saved_result_path is not None
    svg = Path(res.saved_result_path).read_text(encoding="utf-8")
    assert "MOCK PREVIEW" in svg
    assert AI_TRYON_PREVIEW_LABEL in svg


def test_live_flow_uploads_creates_polls_downloads_and_hides_key(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    secret = "clothsy_live_super_secret_xyz"
    _configure_env(monkeypatch, tmp_path, mock_mode=False, api_key=secret, poll_interval=2.5)
    calls: list[dict[str, Any]] = []
    sleeps: list[float] = []
    client = _mock_clothsy_client(calls_log=calls)

    with caplog.at_level(logging.DEBUG):
        res = run_tryon(
            person_image_base64=_b64(_JPEG_A),
            person_mime_type="image/jpeg",
            garment_image_base64=_b64(_PNG_A),
            garment_mime_type="image/png",
            title="Cropped Linen Jacket",
            consent_confirmed=True,
            adult_confirmation=True,
            visitor_id="visitor-1",
            http_client=client,
            sleep_fn=sleeps.append,
        )

    assert res.status == TryOnStatus.COMPLETED
    assert res.is_mock is False
    assert res.cached is False
    assert res.ai_label == AI_TRYON_PREVIEW_LABEL
    assert sleeps == [2.5]  # polled every 2.5s (within 2-3s requirement)

    # Verify exact sequence: 2 uploads -> 1 create -> 2 polls -> 1 download
    assert [c["method"] + " " + httpx.URL(c["url"]).path for c in calls] == [
        "POST /api/v1/images",
        "POST /api/v1/images",
        "POST /api/v1/tryons",
        "GET /api/v1/tryons/job-clothsy-1",
        "GET /api/v1/tryons/job-clothsy-1",
        "GET /result-1.jpg",
    ]
    create_call = calls[2]
    assert create_call["auth"] == f"Bearer {secret}"
    assert create_call["idempotency_key"]
    assert 8 <= len(create_call["idempotency_key"]) <= 128
    create_body = json.loads(create_call["body"])
    assert create_body == {
        "personImageId": "img_1",
        "garmentImageId": "img_2",
        "title": "Cropped Linen Jacket",
        "consent": True,
    }

    # Result download must NOT send API key and must preserve raw bytes verbatim
    assert calls[5]["auth"] is None
    assert Path(res.saved_result_path).read_bytes() == _FAKE_RESULT_BYTES

    # Secret must NEVER appear in response JSON or logs
    assert secret not in res.model_dump_json()
    assert secret not in caplog.text


def test_cache_reuses_result_without_charging_or_calling_provider(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _configure_env(monkeypatch, tmp_path, mock_mode=False, daily_limit=1, visitor_limit=1)
    calls: list[dict[str, Any]] = []
    client = _mock_clothsy_client(calls_log=calls)

    first = run_tryon(
        person_image_base64=_b64(_JPEG_A),
        person_mime_type="image/jpeg",
        garment_image_base64=_b64(_PNG_A),
        garment_mime_type="image/png",
        title="Ivory Shirt",
        consent_confirmed=True,
        adult_confirmation=True,
        visitor_id="visitor-1",
        http_client=client,
        sleep_fn=lambda _: None,
    )
    assert first.cached is False
    assert first.live_calls_remaining_today == 0

    # Repeat with same images & normalized title hits cache despite 0 quota left!
    call_count_before = len(calls)
    second = run_tryon(
        person_image_base64=_b64(_JPEG_A),
        person_mime_type="image/jpeg",
        garment_image_base64=_b64(_PNG_A),
        garment_mime_type="image/png",
        title="  ivory   shirt  ",
        consent_confirmed=True,
        adult_confirmation=True,
        visitor_id="visitor-1",
        http_client=client,
        sleep_fn=lambda _: None,
    )
    assert second.cached is True
    assert second.job_id == first.job_id
    assert len(calls) == call_count_before  # zero extra API calls!

    # Different title produces different cache key
    k1, _ = compute_cache_key(_JPEG_A, _PNG_A, "Shirt A")
    k2, _ = compute_cache_key(_JPEG_A, _PNG_A, "Shirt B")
    k_mock, _ = compute_cache_key(_JPEG_A, _PNG_A, "Shirt A", is_mock=True)
    assert k1 != k2
    assert k1 != k_mock


@pytest.mark.parametrize(
    ("status_code", "error_code"),
    [
        (422, "PERSON_PHOTO_REJECTED"),
        (422, "GARMENT_REJECTED"),
        (422, "IMAGE_REJECTED"),
        (402, "INSUFFICIENT_CREDITS"),
        (429, "RATE_LIMITED"),
    ],
)
def test_friendly_messages_for_create_errors_and_quota_refunded(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    status_code: int,
    error_code: str,
) -> None:
    _configure_env(monkeypatch, tmp_path, mock_mode=False, daily_limit=5, visitor_limit=5)
    calls: list[dict[str, Any]] = []
    client = _mock_clothsy_client(
        create_status=status_code,
        create_body={"error": "raw provider error", "code": error_code},
        calls_log=calls,
    )

    res = run_tryon(
        person_image_base64=_b64(_JPEG_A),
        person_mime_type="image/jpeg",
        garment_image_base64=_b64(_PNG_A),
        garment_mime_type="image/png",
        title="Test Top",
        consent_confirmed=True,
        adult_confirmation=True,
        visitor_id="v1",
        http_client=client,
        sleep_fn=lambda _: None,
    )
    assert res.status == TryOnStatus.FAILED
    assert res.error is not None
    assert res.error.code == error_code
    assert res.error.message == FRIENDLY_ERROR_MESSAGES[error_code]
    # Failed non-billable request must refund the quota slot!
    assert res.live_calls_remaining_today == 5

    # Rate-limited create call retries with the SAME Idempotency-Key
    if error_code == "RATE_LIMITED":
        create_calls = [c for c in calls if "/api/v1/tryons" in c["url"]]
        assert len(create_calls) == 3
        assert len({c["idempotency_key"] for c in create_calls}) == 1


def test_poll_failed_status_and_timeout_refund_quota(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _configure_env(monkeypatch, tmp_path, mock_mode=False, daily_limit=5, visitor_limit=5)

    failed_client = _mock_clothsy_client(
        poll_sequence=[
            {
                "id": "job-clothsy-1",
                "status": "failed",
                "resultUrl": None,
                "message": "Did not pass safety checks.",
            }
        ]
    )
    res_fail = run_tryon(
        person_image_base64=_b64(_JPEG_A),
        person_mime_type="image/jpeg",
        garment_image_base64=_b64(_PNG_A),
        garment_mime_type="image/png",
        title="Failed Tryon",
        consent_confirmed=True,
        adult_confirmation=True,
        visitor_id="v1",
        http_client=failed_client,
        sleep_fn=lambda _: None,
    )
    assert res_fail.status == TryOnStatus.FAILED
    assert res_fail.error.code == "TRYON_FAILED"
    assert res_fail.error.message == FRIENDLY_ERROR_MESSAGES["TRYON_FAILED"]
    assert res_fail.live_calls_remaining_today == 5

    # Poll timeout
    _configure_env(
        monkeypatch,
        tmp_path,
        mock_mode=False,
        poll_interval=0.0,
        poll_timeout=0.05,
    )
    pending_client = _mock_clothsy_client(
        poll_sequence=[{"id": "job-clothsy-1", "status": "pending", "resultUrl": None}]
    )
    clock = iter([0.0, 0.01, 0.06, 0.07])
    monkeypatch.setattr("app.features.try_on.service.time.monotonic", lambda: next(clock, 1.0))

    res_timeout = run_tryon(
        person_image_base64=_b64(_JPEG_B),
        person_mime_type="image/jpeg",
        garment_image_base64=_b64(_PNG_B),
        garment_mime_type="image/png",
        title="Timeout Tryon",
        consent_confirmed=True,
        adult_confirmation=True,
        visitor_id="v1",
        http_client=pending_client,
        sleep_fn=lambda _: None,
    )
    assert res_timeout.status == TryOnStatus.FAILED
    assert res_timeout.error.code == "POLL_TIMEOUT"


def test_daily_and_per_visitor_caps(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _configure_env(monkeypatch, tmp_path, mock_mode=False, daily_limit=3, visitor_limit=2)
    client = _mock_clothsy_client()

    for idx in (1, 2):
        res = run_tryon(
            person_image_base64=_b64(_JPEG_A),
            person_mime_type="image/jpeg",
            garment_image_base64=_b64(_PNG_A),
            garment_mime_type="image/png",
            title=f"Shirt {idx}",
            consent_confirmed=True,
            adult_confirmation=True,
            visitor_id="alice",
            http_client=client,
            sleep_fn=lambda _: None,
        )
        assert res.status == TryOnStatus.COMPLETED

    # Alice hits per-visitor cap (2)
    with pytest.raises(AppError) as exc_alice:
        run_tryon(
            person_image_base64=_b64(_JPEG_A),
            person_mime_type="image/jpeg",
            garment_image_base64=_b64(_PNG_A),
            garment_mime_type="image/png",
            title="Shirt 3",
            consent_confirmed=True,
            adult_confirmation=True,
            visitor_id="alice",
            http_client=client,
            sleep_fn=lambda _: None,
        )
    assert exc_alice.value.status_code == 429
    assert exc_alice.value.code == "visitor_limit_reached"

    # Bob can still make 1 call (daily total becomes 3)
    bob = run_tryon(
        person_image_base64=_b64(_JPEG_B),
        person_mime_type="image/jpeg",
        garment_image_base64=_b64(_PNG_B),
        garment_mime_type="image/png",
        title="Bob Jacket",
        consent_confirmed=True,
        adult_confirmation=True,
        visitor_id="bob",
        http_client=client,
        sleep_fn=lambda _: None,
    )
    assert bob.status == TryOnStatus.COMPLETED

    # Charlie hits global daily cap (3)
    with pytest.raises(AppError) as exc_daily:
        run_tryon(
            person_image_base64=_b64(_JPEG_B),
            person_mime_type="image/jpeg",
            garment_image_base64=_b64(_PNG_A),
            garment_mime_type="image/png",
            title="Charlie Coat",
            consent_confirmed=True,
            adult_confirmation=True,
            visitor_id="charlie",
            http_client=client,
            sleep_fn=lambda _: None,
        )
    assert exc_daily.value.status_code == 429
    assert exc_daily.value.code == "daily_limit_reached"


def test_tryon_endpoints_config_mock_result_and_consent(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    secret = "clothsy_secret_must_never_leak"
    _configure_env(monkeypatch, tmp_path, mock_mode=True, api_key=secret)

    cfg_resp = client.get("/api/try-on/config", headers={"X-Visitor-Id": "browser-1"})
    assert cfg_resp.status_code == 200
    assert cfg_resp.json()["mock_mode"] is True
    assert cfg_resp.json()["ai_label"] == AI_TRYON_PREVIEW_LABEL
    assert secret not in cfg_resp.text

    # Missing adult/consent confirmation rejected (422)
    bad_consent = client.post(
        "/api/try-on",
        json={
            "person_image_base64": _b64(_JPEG_A),
            "person_mime_type": "image/jpeg",
            "garment_image_base64": _b64(_PNG_A),
            "garment_mime_type": "image/png",
            "title": "Linen Kurta",
            "consent_confirmed": True,
            "adult_confirmation": False,
        },
    )
    assert bad_consent.status_code == 422
    assert bad_consent.json()["error"]["code"] == "validation_error"

    # Valid mock request
    create_resp = client.post(
        "/api/try-on",
        headers={"X-Visitor-Id": "browser-1"},
        json={
            "person_image_base64": _b64(_JPEG_A),
            "person_mime_type": "image/jpeg",
            "garment_image_base64": _b64(_PNG_A),
            "garment_mime_type": "image/png",
            "title": "Linen Kurta",
            "consent_confirmed": True,
            "adult_confirmation": True,
        },
    )
    assert create_resp.status_code == 200
    data = create_resp.json()
    assert data["is_mock"] is True
    assert data["status"] == "completed"
    assert data["ai_label"] == AI_TRYON_PREVIEW_LABEL
    assert secret not in create_resp.text

    job_id = data["job_id"]
    poll_resp = client.get(f"/api/try-on/{job_id}")
    assert poll_resp.status_code == 200
    assert poll_resp.json()["job_id"] == job_id

    img_resp = client.get(f"/api/try-on/{job_id}/result")
    assert img_resp.status_code == 200
    assert "image/svg+xml" in img_resp.headers["content-type"]
    assert "MOCK PREVIEW" in img_resp.text

    # Path traversal / unknown job id
    assert client.get("/api/try-on/does-not-exist").status_code == 404


def test_gitignore_excludes_uploads_and_results() -> None:
    gitignore = (Path(__file__).resolve().parents[2] / ".gitignore").read_text(encoding="utf-8")
    assert "uploads/" in gitignore
    assert "results/" in gitignore
    assert "backend/data/" in gitignore


def test_garment_image_ref_resolves_raster_and_rejects_svg_or_traversal(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    storage_dir = tmp_path / "storage"
    images_dir = tmp_path / "sample-images"
    images_dir.mkdir(parents=True)
    (images_dir / "shirt.png").write_bytes(_PNG_A)
    (images_dir / "shirt-placeholder.svg").write_text("<svg/>", encoding="utf-8")

    _configure_env(monkeypatch, storage_dir, mock_mode=True)

    # Valid raster sample-images ref succeeds in mock mode
    ok = run_tryon(
        person_image_base64=_b64(_JPEG_A),
        person_mime_type="image/jpeg",
        garment_image_ref="sample-images/shirt.png",
        title="Raster Shirt",
        consent_confirmed=True,
        adult_confirmation=True,
        sample_images_dir=images_dir,
    )
    assert ok.status == TryOnStatus.COMPLETED
    assert ok.is_mock is True

    # SVG placeholder rejected with friendly error
    with pytest.raises(AppError) as svg_exc:
        run_tryon(
            person_image_base64=_b64(_JPEG_A),
            person_mime_type="image/jpeg",
            garment_image_ref="sample-images/shirt-placeholder.svg",
            title="SVG Shirt",
            consent_confirmed=True,
            adult_confirmation=True,
            sample_images_dir=images_dir,
        )
    assert svg_exc.value.status_code == 400
    assert svg_exc.value.code == "UNSUPPORTED_IMAGE"

    # Path traversal rejected
    with pytest.raises(AppError) as trav_exc:
        run_tryon(
            person_image_base64=_b64(_JPEG_A),
            person_mime_type="image/jpeg",
            garment_image_ref="sample-images/../secret.png",
            title="Traversal",
            consent_confirmed=True,
            adult_confirmation=True,
            sample_images_dir=images_dir,
        )
    assert trav_exc.value.status_code == 400
    assert trav_exc.value.code == "INVALID_IMAGE_REF"
