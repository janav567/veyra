"""Clothsy AI virtual try-on backend integration (Task J4).

Security & privacy rules:
- CLOTHSY_API_KEY is read strictly from env on the backend; never logged or returned.
- Result images are downloaded and saved unmodified (preserves XMP AI content label).
- Uploads and results live under gitignored storage directories.
- Cache key hashes (person_bytes, garment_bytes, normalized_title) so repeats cost 0.
- Daily and per-visitor caps limit live Clothsy calls (mock & cache hits are free).
- MOCK_TRYON=true returns a clearly labelled mock SVG preview without calling Clothsy.
"""

import base64
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import html
import json
import logging
import os
from pathlib import Path
import re
import threading
import time
from typing import Any
from uuid import uuid4

import httpx

from app.core.errors import AppError
from app.database.seed import SAMPLE_IMAGES_DIR
from app.features.analysis.service import decode_and_validate_image
from app.models.enums import TryOnStatus
from app.schemas.try_on import TryOnError
from app.schemas.try_on_api import (
    AI_TRYON_PREVIEW_LABEL,
    TryOnConfigResponse,
    TryOnResultResponse,
)
from app.utils.paths import BACKEND_DIR

logger = logging.getLogger("veyra.try_on")

_STORE_LOCK = threading.Lock()
_SAFE_JOB_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")

_MIME_TO_EXT = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/svg+xml": ".svg",
}

_EXT_TO_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
}

_RETRYABLE_STATUS_CODES = {429, 500, 502, 503}

FRIENDLY_ERROR_MESSAGES: dict[str, str] = {
    "PERSON_PHOTO_REJECTED": (
        "Your photo couldn't be used. Please upload a clear photo showing "
        "exactly one consenting adult facing the camera."
    ),
    "GARMENT_REJECTED": (
        "This garment image isn't eligible for virtual try-on. "
        "Please try a different garment photo."
    ),
    "IMAGE_REJECTED": (
        "One of the uploaded images couldn't be used for virtual try-on. "
        "Please try clearer JPEG or PNG images."
    ),
    "INSUFFICIENT_CREDITS": (
        "Virtual try-on is temporarily out of credits. Please try again later "
        "or switch to mock preview mode."
    ),
    "RATE_LIMITED": (
        "Too many try-on requests right now. Please wait a moment and try again."
    ),
    "UNSUPPORTED_IMAGE": "Only JPEG and PNG images are supported.",
    "IMAGE_TOO_LARGE": "Each image must be 4 MB or smaller.",
    "INVALID_API_KEY": (
        "Virtual try-on authentication failed on the server. "
        "Please contact support or check server configuration."
    ),
    "MISSING_API_KEY": (
        "Virtual try-on is not configured on the server yet. "
        "Enable MOCK_TRYON=true for a simulated preview."
    ),
    "CONSENT_REQUIRED": (
        "Please confirm that the photo shows an adult who consents to virtual try-on."
    ),
    "MISSING_IDEMPOTENCY_KEY": (
        "Could not start the try-on request. Please try again."
    ),
    "INVALID_IMAGE_ID": (
        "An uploaded image expired before the try-on started. Please try again."
    ),
    "START_FAILED": (
        "The try-on couldn't be started and no credit was used. Please try again."
    ),
    "INTERNAL_ERROR": (
        "The try-on provider hit a temporary issue. Please try again in a moment."
    ),
    "UNAVAILABLE": (
        "Virtual try-on is temporarily unavailable. Please try again shortly."
    ),
    "NOT_FOUND": "The requested try-on job could not be found.",
    "TRYON_FAILED": (
        "The try-on could not be finished. No credit was used — "
        "please try another photo or garment."
    ),
    "POLL_TIMEOUT": (
        "The try-on is taking longer than expected. Please try again in a moment."
    ),
    "RESULT_DOWNLOAD_FAILED": (
        "The try-on finished, but saving the preview failed. Please try again."
    ),
}


@dataclass(frozen=True)
class TryOnRuntimeConfig:
    api_key: str | None
    base_url: str
    poll_interval_seconds: float
    poll_timeout_seconds: float
    mock_mode: bool
    daily_limit: int
    visitor_daily_limit: int
    storage_dir: Path


def _parse_bool(raw: str | None, default: bool = False) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _resolve_storage_dir(raw: str | None) -> Path:
    path = Path(raw or "./data/try_on")
    if not path.is_absolute():
        path = (BACKEND_DIR / path).resolve()
    return path


def get_tryon_runtime_config() -> TryOnRuntimeConfig:
    api_key = (os.getenv("CLOTHSY_API_KEY") or "").strip() or None
    base_url = (
        os.getenv("CLOTHSY_API_BASE_URL")
        or "https://api.clothsyai.fabricvton.com/api/v1"
    ).rstrip("/")
    poll_interval = float(os.getenv("CLOTHSY_POLL_INTERVAL_SECONDS", "2.5"))
    poll_timeout = float(os.getenv("CLOTHSY_POLL_TIMEOUT_SECONDS", "90"))
    mock_mode = _parse_bool(os.getenv("MOCK_TRYON"), default=False)
    daily_limit = max(0, int(os.getenv("TRYON_DAILY_LIMIT", "20")))
    visitor_limit = max(0, int(os.getenv("TRYON_VISITOR_DAILY_LIMIT", "5")))
    storage_dir = _resolve_storage_dir(os.getenv("TRYON_STORAGE_DIR"))
    return TryOnRuntimeConfig(
        api_key=api_key,
        base_url=base_url,
        poll_interval_seconds=max(0.0, poll_interval),
        poll_timeout_seconds=max(0.1, poll_timeout),
        mock_mode=mock_mode,
        daily_limit=daily_limit,
        visitor_daily_limit=visitor_limit,
        storage_dir=storage_dir,
    )


def _ensure_dirs(storage_dir: Path) -> tuple[Path, Path, Path]:
    uploads_dir = storage_dir / "uploads"
    results_dir = storage_dir / "results"
    jobs_dir = storage_dir / "jobs"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)
    jobs_dir.mkdir(parents=True, exist_ok=True)
    return uploads_dir, results_dir, jobs_dir


def _today_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _hash_visitor(visitor_id: str | None) -> str:
    raw = (visitor_id or "anonymous").strip() or "anonymous"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def compute_cache_key(
    person_bytes: bytes,
    garment_bytes: bytes,
    title: str,
    *,
    is_mock: bool = False,
) -> tuple[str, str]:
    """Return (cache_key, raw_hex) hashing person bytes, garment bytes, and title."""
    normalized_title = " ".join(title.strip().lower().split())
    digest = hashlib.sha256()
    digest.update(person_bytes)
    digest.update(b"\x00")
    digest.update(garment_bytes)
    digest.update(b"\x00")
    digest.update(normalized_title.encode("utf-8"))
    raw_hex = digest.hexdigest()
    prefix = "sha256:mock:" if is_mock else "sha256:"
    return f"{prefix}{raw_hex}", raw_hex


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write_json(path: Path, data: Any) -> None:
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp_path.replace(path)


def _get_usage_counts(cfg: TryOnRuntimeConfig, visitor_id: str | None) -> tuple[int, int]:
    usage_path = cfg.storage_dir / "usage.json"
    today = _today_utc()
    v_hash = _hash_visitor(visitor_id)
    with _STORE_LOCK:
        usage = _read_json(usage_path, {})
        day_entry = usage.get(today, {})
        daily_used = int(day_entry.get("total", 0))
        visitor_used = int(day_entry.get("visitors", {}).get(v_hash, 0))
    return daily_used, visitor_used


def _reserve_live_quota(cfg: TryOnRuntimeConfig, visitor_id: str | None) -> tuple[int, int]:
    """Atomically check and increment daily & per-visitor live-call counters."""
    _ensure_dirs(cfg.storage_dir)
    usage_path = cfg.storage_dir / "usage.json"
    today = _today_utc()
    v_hash = _hash_visitor(visitor_id)
    with _STORE_LOCK:
        usage = _read_json(usage_path, {})
        day_entry = usage.setdefault(today, {"total": 0, "visitors": {}})
        daily_used = int(day_entry.get("total", 0))
        visitors = day_entry.setdefault("visitors", {})
        visitor_used = int(visitors.get(v_hash, 0))

        if daily_used >= cfg.daily_limit:
            raise AppError(
                "Today's live virtual try-on limit has been reached. "
                "Please try again tomorrow or use mock preview mode.",
                status_code=429,
                code="daily_limit_reached",
                details={"daily_limit": cfg.daily_limit},
            )
        if visitor_used >= cfg.visitor_daily_limit:
            raise AppError(
                "You have reached your daily virtual try-on limit. "
                "Please try again tomorrow.",
                status_code=429,
                code="visitor_limit_reached",
                details={"visitor_daily_limit": cfg.visitor_daily_limit},
            )

        daily_used += 1
        visitor_used += 1
        day_entry["total"] = daily_used
        visitors[v_hash] = visitor_used
        _write_json(usage_path, usage)
    return daily_used, visitor_used


def _release_live_quota(cfg: TryOnRuntimeConfig, visitor_id: str | None) -> None:
    """Decrement a previously reserved live quota slot on non-billable failure."""
    usage_path = cfg.storage_dir / "usage.json"
    today = _today_utc()
    v_hash = _hash_visitor(visitor_id)
    with _STORE_LOCK:
        usage = _read_json(usage_path, {})
        day_entry = usage.get(today)
        if not day_entry:
            return
        day_entry["total"] = max(0, int(day_entry.get("total", 0)) - 1)
        visitors = day_entry.get("visitors", {})
        if v_hash in visitors:
            visitors[v_hash] = max(0, int(visitors[v_hash]) - 1)
        _write_json(usage_path, usage)


def get_public_tryon_config(visitor_id: str | None = None) -> TryOnConfigResponse:
    """Return non-secret try-on config and remaining daily quotas."""
    cfg = get_tryon_runtime_config()
    daily_used, visitor_used = _get_usage_counts(cfg, visitor_id)
    return TryOnConfigResponse(
        mock_mode=cfg.mock_mode,
        daily_limit=cfg.daily_limit,
        visitor_daily_limit=cfg.visitor_daily_limit,
        daily_used=daily_used,
        daily_remaining=max(0, cfg.daily_limit - daily_used),
        visitor_used=visitor_used,
        visitor_remaining=max(0, cfg.visitor_daily_limit - visitor_used),
        ai_label=AI_TRYON_PREVIEW_LABEL,
    )


def _save_job(jobs_dir: Path, job: TryOnResultResponse, *, cache_index_key: str | None = None) -> None:
    job_path = jobs_dir / f"{job.job_id}.json"
    index_path = jobs_dir / "cache_index.json"
    with _STORE_LOCK:
        _write_json(job_path, job.model_dump(mode="json"))
        if cache_index_key:
            index = _read_json(index_path, {})
            index[cache_index_key] = job.job_id
            _write_json(index_path, index)


def _lookup_cached_job(cfg: TryOnRuntimeConfig, cache_key: str) -> TryOnResultResponse | None:
    _, _, jobs_dir = _ensure_dirs(cfg.storage_dir)
    index_path = jobs_dir / "cache_index.json"
    with _STORE_LOCK:
        index = _read_json(index_path, {})
        job_id = index.get(cache_key)
    if not job_id or not _SAFE_JOB_ID_RE.match(job_id):
        return None
    job_path = jobs_dir / f"{job_id}.json"
    data = _read_json(job_path, None)
    if not data:
        return None
    job = TryOnResultResponse.model_validate(data)
    if job.status != TryOnStatus.COMPLETED or not job.saved_result_path:
        return None
    result_path = Path(job.saved_result_path)
    if not result_path.is_file():
        return None
    return job


def get_tryon_job(job_id: str) -> TryOnResultResponse:
    if not _SAFE_JOB_ID_RE.match(job_id):
        raise AppError("Invalid try-on job id.", status_code=400, code="invalid_job_id")
    cfg = get_tryon_runtime_config()
    _, _, jobs_dir = _ensure_dirs(cfg.storage_dir)
    data = _read_json(jobs_dir / f"{job_id}.json", None)
    if not data:
        raise AppError(
            FRIENDLY_ERROR_MESSAGES["NOT_FOUND"],
            status_code=404,
            code="NOT_FOUND",
        )
    return TryOnResultResponse.model_validate(data)


def get_tryon_result_file(job_id: str) -> tuple[Path, str]:
    """Resolve and validate the local saved result file for streaming to the browser."""
    job = get_tryon_job(job_id)
    if not job.saved_result_path:
        raise AppError(
            "No preview image is available for this try-on job.",
            status_code=404,
            code="result_not_found",
        )
    cfg = get_tryon_runtime_config()
    _, results_dir, _ = _ensure_dirs(cfg.storage_dir)
    candidate = Path(job.saved_result_path).resolve()
    if not candidate.is_relative_to(results_dir.resolve()) or not candidate.is_file():
        raise AppError(
            "Saved try-on preview file is unavailable.",
            status_code=404,
            code="result_not_found",
        )
    media_type = _EXT_TO_MIME.get(candidate.suffix.lower(), "application/octet-stream")
    return candidate, media_type


def _friendly_error(code: str | None, fallback_detail: str | None = None) -> TryOnError:
    normalized = (code or "INTERNAL_ERROR").strip().upper()
    message = FRIENDLY_ERROR_MESSAGES.get(
        normalized,
        fallback_detail or "Virtual try-on could not be completed. Please try again.",
    )
    retryable = normalized in {
        "RATE_LIMITED",
        "INTERNAL_ERROR",
        "START_FAILED",
        "UNAVAILABLE",
        "TRYON_FAILED",
        "POLL_TIMEOUT",
        "RESULT_DOWNLOAD_FAILED",
    }
    return TryOnError(code=normalized, message=message, retryable=retryable)


def _extract_clothsy_error_code(response: httpx.Response) -> tuple[str | None, str | None]:
    try:
        body = response.json()
        if isinstance(body, dict):
            return body.get("code"), body.get("error")
    except ValueError:
        pass
    if response.status_code == 401:
        return "INVALID_API_KEY", None
    if response.status_code == 402:
        return "INSUFFICIENT_CREDITS", None
    if response.status_code == 429:
        return "RATE_LIMITED", None
    return "INTERNAL_ERROR", None


def _retry_after_seconds(response: httpx.Response, default_wait: float) -> float:
    raw = response.headers.get("Retry-After")
    if raw:
        try:
            return min(5.0, max(0.0, float(raw)))
        except ValueError:
            pass
    return min(4.0, default_wait)


def _post_with_retries(
    client: httpx.Client,
    url: str,
    *,
    sleep_fn: Callable[[float], None],
    max_retries: int = 2,
    **kwargs: Any,
) -> httpx.Response:
    last_exc: httpx.HTTPError | None = None
    for attempt in range(max_retries + 1):
        try:
            response = client.post(url, **kwargs)
        except httpx.HTTPError as exc:
            last_exc = exc
            if attempt >= max_retries:
                raise
            sleep_fn(float(2**attempt))
            continue

        if response.status_code not in _RETRYABLE_STATUS_CODES or attempt >= max_retries:
            return response
        sleep_fn(_retry_after_seconds(response, default_wait=float(2**attempt)))

    assert last_exc is not None
    raise last_exc


def _render_mock_preview_svg(title: str) -> bytes:
    safe_title = html.escape(title[:80])
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="768" height="960" viewBox="0 0 768 960" role="img" aria-label="Mock AI-generated appearance preview, not a fit check">
  <rect width="768" height="960" fill="#f9f7f2"/>
  <rect x="36" y="36" width="696" height="888" rx="28" fill="#ffffff" stroke="#d9d0c1" stroke-width="2"/>
  <rect x="144" y="96" width="480" height="56" rx="28" fill="#fef3c7" stroke="#f59e0b" stroke-width="1.5"/>
  <text x="384" y="131" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="20" font-weight="700" fill="#92400e">MOCK PREVIEW — NO CREDITS USED</text>
  <rect x="194" y="210" width="380" height="440" rx="24" fill="#ece7dc" stroke="#344b39" stroke-width="2" stroke-dasharray="10 8"/>
  <text x="384" y="405" text-anchor="middle" font-family="Georgia, serif" font-size="28" fill="#242a24">{safe_title}</text>
  <text x="384" y="452" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="18" fill="#535a53">Simulated Try-On Preview</text>
  <text x="384" y="484" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="15" fill="#535a53">(MOCK_TRYON=true)</text>
  <text x="384" y="750" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="20" font-weight="600" fill="#344b39">{AI_TRYON_PREVIEW_LABEL}</text>
  <text x="384" y="794" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="15" fill="#535a53">Use the Garment Check evaluator for fit, dressing ease, and budget.</text>
</svg>
"""
    return svg.encode("utf-8")


def _save_upload(uploads_dir: Path, data: bytes, mime_type: str) -> str:
    ext = _MIME_TO_EXT.get(mime_type, ".jpg")
    file_hash = hashlib.sha256(data).hexdigest()
    path = uploads_dir / f"{file_hash}{ext}"
    if not path.exists():
        path.write_bytes(data)
    return f"uploads/{path.name}"


def _build_failed_response(
    *,
    job_id: str,
    person_ref: str,
    garment_ref: str,
    garment_id: str | None,
    title: str,
    cache_key: str,
    error: TryOnError,
    cfg: TryOnRuntimeConfig,
    visitor_id: str | None,
    provider_note: str | None = None,
) -> TryOnResultResponse:
    now = datetime.now(timezone.utc)
    daily_used, visitor_used = _get_usage_counts(cfg, visitor_id)
    return TryOnResultResponse(
        job_id=job_id,
        status=TryOnStatus.FAILED,
        person_image_ref=person_ref,
        garment_image_ref=garment_ref,
        garment_id=garment_id,
        generated_image_ref=None,
        saved_result_path=None,
        cache_key=cache_key,
        provider_status_note=provider_note,
        error=error,
        created_at=now,
        updated_at=now,
        title=title,
        is_mock=False,
        cached=False,
        ai_label=AI_TRYON_PREVIEW_LABEL,
        result_url=None,
        live_calls_remaining_today=max(0, cfg.daily_limit - daily_used),
        visitor_calls_remaining_today=max(0, cfg.visitor_daily_limit - visitor_used),
    )


def resolve_sample_garment_image(
    garment_image_ref: str,
    images_dir: Path = SAMPLE_IMAGES_DIR,
) -> tuple[bytes, str]:
    """Load and validate a committed JPEG/PNG from sample-images/ for try-on."""
    cleaned = garment_image_ref.strip()
    if not cleaned.startswith("sample-images/") or ".." in cleaned:
        raise AppError(
            "garment_image_ref must point to a committed file inside sample-images/.",
            status_code=400,
            code="INVALID_IMAGE_REF",
        )

    filename = cleaned[len("sample-images/") :]
    if not filename or "/" in filename or "\\" in filename:
        raise AppError(
            "Invalid sample-images filename.",
            status_code=400,
            code="INVALID_IMAGE_REF",
        )

    base_dir = images_dir.resolve()
    candidate = (base_dir / filename).resolve()
    if not candidate.is_relative_to(base_dir) or not candidate.is_file():
        raise AppError(
            f"Sample garment image '{filename}' was not found.",
            status_code=404,
            code="IMAGE_NOT_FOUND",
        )

    suffix = candidate.suffix.lower()
    if suffix == ".svg":
        raise AppError(
            "Placeholder SVG illustrations cannot be sent to Clothsy AI. "
            "Upload a JPEG/PNG garment photo or use View Saved Sample Preview.",
            status_code=400,
            code="UNSUPPORTED_IMAGE",
        )
    if suffix in (".jpg", ".jpeg"):
        mime_type = "image/jpeg"
    elif suffix == ".png":
        mime_type = "image/png"
    else:
        raise AppError(
            FRIENDLY_ERROR_MESSAGES["UNSUPPORTED_IMAGE"],
            status_code=400,
            code="UNSUPPORTED_IMAGE",
        )

    raw_bytes = candidate.read_bytes()
    b64 = base64.b64encode(raw_bytes).decode("ascii")
    return decode_and_validate_image(b64, mime_type), mime_type


def run_tryon(
    *,
    person_image_base64: str,
    person_mime_type: str,
    garment_image_base64: str | None = None,
    garment_mime_type: str | None = None,
    garment_image_ref: str | None = None,
    title: str,
    garment_id: str | None = None,
    consent_confirmed: bool,
    adult_confirmation: bool,
    visitor_id: str | None = None,
    http_client: httpx.Client | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    sample_images_dir: Path = SAMPLE_IMAGES_DIR,
) -> TryOnResultResponse:
    """Validate, cache-check, optionally mock, or execute Clothsy try-on flow."""
    if not consent_confirmed or not adult_confirmation:
        raise AppError(
            FRIENDLY_ERROR_MESSAGES["CONSENT_REQUIRED"],
            status_code=403,
            code="CONSENT_REQUIRED",
        )

    person_bytes = decode_and_validate_image(person_image_base64, person_mime_type)
    if garment_image_base64 and garment_mime_type:
        garment_bytes = decode_and_validate_image(garment_image_base64, garment_mime_type)
        effective_garment_mime = garment_mime_type
    elif garment_image_ref:
        garment_bytes, effective_garment_mime = resolve_sample_garment_image(
            garment_image_ref, images_dir=sample_images_dir
        )
    else:
        raise AppError(
            "Provide either garment_image_base64 or garment_image_ref.",
            status_code=400,
            code="INVALID_IMAGE",
        )
    clean_title = title.strip()

    cfg = get_tryon_runtime_config()
    uploads_dir, results_dir, jobs_dir = _ensure_dirs(cfg.storage_dir)

    person_ref = _save_upload(uploads_dir, person_bytes, person_mime_type)
    garment_ref = _save_upload(uploads_dir, garment_bytes, effective_garment_mime)

    cache_key, raw_hex = compute_cache_key(
        person_bytes, garment_bytes, clean_title, is_mock=cfg.mock_mode
    )

    # Cache hit: zero credits, does NOT consume daily or visitor caps!
    cached_job = _lookup_cached_job(cfg, cache_key)
    if cached_job is not None:
        daily_used, visitor_used = _get_usage_counts(cfg, visitor_id)
        return cached_job.model_copy(
            update={
                "cached": True,
                "result_url": f"/api/try-on/{cached_job.job_id}/result",
                "live_calls_remaining_today": max(0, cfg.daily_limit - daily_used),
                "visitor_calls_remaining_today": max(
                    0, cfg.visitor_daily_limit - visitor_used
                ),
            }
        )

    now = datetime.now(timezone.utc)
    job_id = f"tryon-{uuid4().hex[:12]}"

    # MOCK_TRYON mode: clearly labelled local preview, zero API calls, zero credits.
    if cfg.mock_mode:
        svg_bytes = _render_mock_preview_svg(clean_title)
        result_path = results_dir / f"mock-{raw_hex[:24]}.svg"
        result_path.write_bytes(svg_bytes)
        daily_used, visitor_used = _get_usage_counts(cfg, visitor_id)
        job = TryOnResultResponse(
            job_id=job_id,
            status=TryOnStatus.COMPLETED,
            person_image_ref=person_ref,
            garment_image_ref=garment_ref,
            garment_id=garment_id,
            generated_image_ref=f"/api/try-on/{job_id}/result",
            saved_result_path=str(result_path),
            cache_key=cache_key,
            provider_status_note=(
                "MOCK_TRYON mode is enabled — simulated preview only, no Clothsy credits used."
            ),
            error=None,
            created_at=now,
            updated_at=now,
            title=clean_title,
            is_mock=True,
            cached=False,
            ai_label=AI_TRYON_PREVIEW_LABEL,
            result_url=f"/api/try-on/{job_id}/result",
            live_calls_remaining_today=max(0, cfg.daily_limit - daily_used),
            visitor_calls_remaining_today=max(0, cfg.visitor_daily_limit - visitor_used),
        )
        _save_job(jobs_dir, job, cache_index_key=cache_key)
        return job

    # Live mode requires CLOTHSY_API_KEY
    if not cfg.api_key:
        raise AppError(
            FRIENDLY_ERROR_MESSAGES["MISSING_API_KEY"],
            status_code=503,
            code="MISSING_API_KEY",
        )

    # Enforce daily & per-visitor caps before making any live calls.
    _reserve_live_quota(cfg, visitor_id)
    auth_headers = {"Authorization": f"Bearer {cfg.api_key}"}
    idempotency_key = f"veyra-{raw_hex[:40]}"

    def _fail_and_release(
        code: str | None,
        fallback_detail: str | None = None,
        provider_note: str | None = None,
    ) -> TryOnResultResponse:
        _release_live_quota(cfg, visitor_id)
        err = _friendly_error(code, fallback_detail)
        failed_job = _build_failed_response(
            job_id=job_id,
            person_ref=person_ref,
            garment_ref=garment_ref,
            garment_id=garment_id,
            title=clean_title,
            cache_key=cache_key,
            error=err,
            cfg=cfg,
            visitor_id=visitor_id,
            provider_note=provider_note,
        )
        _save_job(jobs_dir, failed_job)
        return failed_job

    own_client = http_client is None
    client = http_client or httpx.Client(timeout=30.0)
    try:
        # 1. Upload person image & garment image (free; 24h lifetime)
        try:
            person_ext = _MIME_TO_EXT.get(person_mime_type, ".jpg")
            person_upload = _post_with_retries(
                client,
                f"{cfg.base_url}/images",
                sleep_fn=sleep_fn,
                headers=auth_headers,
                files={"file": (f"person{person_ext}", person_bytes, person_mime_type)},
            )
            if person_upload.status_code not in (200, 201):
                code, _ = _extract_clothsy_error_code(person_upload)
                logger.warning("Clothsy person upload failed with status %s (%s)", person_upload.status_code, code)
                return _fail_and_release(code)
            person_image_id = person_upload.json()["id"]

            garment_ext = _MIME_TO_EXT.get(effective_garment_mime, ".jpg")
            garment_upload = _post_with_retries(
                client,
                f"{cfg.base_url}/images",
                sleep_fn=sleep_fn,
                headers=auth_headers,
                files={"file": (f"garment{garment_ext}", garment_bytes, effective_garment_mime)},
            )
            if garment_upload.status_code not in (200, 201):
                code, _ = _extract_clothsy_error_code(garment_upload)
                logger.warning("Clothsy garment upload failed with status %s (%s)", garment_upload.status_code, code)
                return _fail_and_release(code)
            garment_image_id = garment_upload.json()["id"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.warning("Clothsy image upload error: %s", type(exc).__name__)
            return _fail_and_release("UNAVAILABLE")

        # 2. Create try-on with Idempotency-Key, title, and consent=true
        try:
            create_resp = _post_with_retries(
                client,
                f"{cfg.base_url}/tryons",
                sleep_fn=sleep_fn,
                headers={
                    **auth_headers,
                    "Idempotency-Key": idempotency_key,
                    "Content-Type": "application/json",
                },
                json={
                    "personImageId": person_image_id,
                    "garmentImageId": garment_image_id,
                    "title": clean_title,
                    "consent": True,
                },
            )
        except httpx.HTTPError as exc:
            logger.warning("Clothsy create try-on error: %s", type(exc).__name__)
            return _fail_and_release("START_FAILED")

        if create_resp.status_code not in (200, 201, 202):
            code, _ = _extract_clothsy_error_code(create_resp)
            logger.warning("Clothsy create try-on rejected: status=%s code=%s", create_resp.status_code, code)
            return _fail_and_release(code)

        try:
            clothsy_job_id = create_resp.json()["id"]
        except (KeyError, ValueError):
            return _fail_and_release("START_FAILED")

        # 3. Poll GET /tryons/{id} every 2-3s until success, failed, or timeout
        deadline = time.monotonic() + cfg.poll_timeout_seconds
        result_remote_url: str | None = None
        while True:
            try:
                poll_resp = client.get(
                    f"{cfg.base_url}/tryons/{clothsy_job_id}",
                    headers=auth_headers,
                )
            except httpx.HTTPError as exc:
                logger.warning("Clothsy poll error: %s", type(exc).__name__)
                if time.monotonic() >= deadline:
                    return _fail_and_release("POLL_TIMEOUT")
                sleep_fn(cfg.poll_interval_seconds)
                continue

            if poll_resp.status_code in _RETRYABLE_STATUS_CODES:
                if time.monotonic() >= deadline:
                    code, _ = _extract_clothsy_error_code(poll_resp)
                    return _fail_and_release(code or "RATE_LIMITED")
                sleep_fn(_retry_after_seconds(poll_resp, cfg.poll_interval_seconds))
                continue

            if poll_resp.status_code != 200:
                code, _ = _extract_clothsy_error_code(poll_resp)
                return _fail_and_release(code)

            try:
                poll_data = poll_resp.json()
            except ValueError:
                return _fail_and_release("INTERNAL_ERROR")

            status_value = str(poll_data.get("status", "")).lower()
            if status_value == "success":
                result_remote_url = poll_data.get("resultUrl")
                break
            if status_value == "failed":
                return _fail_and_release(
                    "TRYON_FAILED",
                    provider_note=poll_data.get("message"),
                )

            if time.monotonic() >= deadline:
                return _fail_and_release("POLL_TIMEOUT")
            sleep_fn(cfg.poll_interval_seconds)

        if not result_remote_url:
            return _fail_and_release("RESULT_DOWNLOAD_FAILED")

        # 4. Download raw bytes WITHOUT sending CLOTHSY_API_KEY and WITHOUT re-encoding
        # so Clothsy's XMP AI content label stays intact.
        try:
            img_resp = client.get(result_remote_url)
            if img_resp.status_code != 200 or not img_resp.content:
                logger.warning("Failed to download Clothsy result: status=%s", img_resp.status_code)
                return _fail_and_release("RESULT_DOWNLOAD_FAILED")
        except httpx.HTTPError as exc:
            logger.warning("Clothsy result download error: %s", type(exc).__name__)
            return _fail_and_release("RESULT_DOWNLOAD_FAILED")

        content_type = img_resp.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        ext = _MIME_TO_EXT.get(content_type)
        if ext is None:
            if img_resp.content.startswith(b"\x89PNG\r\n\x1a\n"):
                ext = ".png"
            elif img_resp.content.startswith(b"RIFF") and b"WEBP" in img_resp.content[:12]:
                ext = ".webp"
            else:
                ext = ".jpg"

        result_path = results_dir / f"{raw_hex[:24]}{ext}"
        result_path.write_bytes(img_resp.content)

        daily_used, visitor_used = _get_usage_counts(cfg, visitor_id)
        finished_at = datetime.now(timezone.utc)
        job = TryOnResultResponse(
            job_id=job_id,
            status=TryOnStatus.COMPLETED,
            person_image_ref=person_ref,
            garment_image_ref=garment_ref,
            garment_id=garment_id,
            generated_image_ref=f"/api/try-on/{job_id}/result",
            saved_result_path=str(result_path),
            cache_key=cache_key,
            provider_status_note=None,
            error=None,
            created_at=now,
            updated_at=finished_at,
            title=clean_title,
            is_mock=False,
            cached=False,
            ai_label=AI_TRYON_PREVIEW_LABEL,
            result_url=f"/api/try-on/{job_id}/result",
            live_calls_remaining_today=max(0, cfg.daily_limit - daily_used),
            visitor_calls_remaining_today=max(0, cfg.visitor_daily_limit - visitor_used),
        )
        _save_job(jobs_dir, job, cache_index_key=cache_key)
        return job
    finally:
        if own_client:
            client.close()
