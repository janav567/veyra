"""Gemini vision analysis service for upper-body garment construction (Task J3).

Detects only:
  - opening_type
  - closure_type
  - neckline_type
  - stretch
  - per-field confidence (0.0 to 1.0)

Never guesses body or garment measurements from a photo.
Falls back cleanly to manual entry when GEMINI_API_KEY is missing or the call fails.
"""

import base64
import binascii
import json
import logging
import os
from typing import Any

import httpx
from pydantic import ValidationError

from app.core.config import settings
from app.core.errors import AppError
from app.models.enums import (
    ClosureType,
    NecklineType,
    OpeningType,
    StretchLevel,
    UncertaintyLevel,
)
from app.schemas.analysis import (
    GarmentAnalysisResponse,
    MAX_GARMENT_IMAGE_BYTES,
)
from app.schemas.recommendation import ReferenceGarmentAnalysis

logger = logging.getLogger("veyra.analysis")

CORE_DETECTED_FIELDS = (
    "opening_type",
    "closure_type",
    "neckline_type",
    "stretch",
)

# Predictions below this confidence score are coerced to None (unknown).
LOW_CONFIDENCE_UNKNOWN_THRESHOLD = 0.5

_JPEG_MAGIC = b"\xff\xd8\xff"
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

_ANALYSIS_PROMPT = (
    "You are analyzing a single upper-body garment photograph for accessibility "
    "and dressing-ease attributes. Return ONLY the JSON object matching the "
    "provided schema with these four attributes: opening_type, closure_type, "
    "neckline_type, and stretch, plus a confidence score between 0.0 and 1.0 for "
    "each attribute in field_confidence. "
    "Rules: "
    "1) If an attribute is hidden, ambiguous, or you are unsure, set its value to "
    "null and give a low confidence score. "
    "2) Never guess or return any body or garment measurements (cm, inches, or size)."
)


def _build_response_schema() -> dict[str, Any]:
    return {
        "type": "OBJECT",
        "properties": {
            "opening_type": {
                "type": "STRING",
                "enum": [e.value for e in OpeningType],
                "nullable": True,
            },
            "closure_type": {
                "type": "STRING",
                "enum": [e.value for e in ClosureType],
                "nullable": True,
            },
            "neckline_type": {
                "type": "STRING",
                "enum": [e.value for e in NecklineType],
                "nullable": True,
            },
            "stretch": {
                "type": "STRING",
                "enum": [e.value for e in StretchLevel],
                "nullable": True,
            },
            "field_confidence": {
                "type": "OBJECT",
                "properties": {
                    field_name: {"type": "NUMBER", "nullable": True}
                    for field_name in CORE_DETECTED_FIELDS
                },
                "required": list(CORE_DETECTED_FIELDS),
            },
        },
        "required": [*CORE_DETECTED_FIELDS, "field_confidence"],
    }


def decode_and_validate_image(image_base64: str, mime_type: str) -> bytes:
    """Decode base64 JPEG/PNG bytes and verify MIME type, magic bytes, and 4 MB limit."""
    raw = image_base64.strip()
    if raw.startswith("data:"):
        header, sep, remainder = raw.partition(",")
        if not sep or ";base64" not in header.lower():
            raise AppError(
                "Invalid image data URL encoding.",
                status_code=400,
                code="invalid_image",
            )
        declared_in_header = header[5:].split(";", 1)[0].strip().lower()
        if declared_in_header and declared_in_header != mime_type:
            raise AppError(
                "Image data URL MIME type does not match mime_type field.",
                status_code=400,
                code="invalid_image_type",
            )
        raw = remainder.strip()

    try:
        image_bytes = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise AppError(
            "Image data is not valid base64.",
            status_code=400,
            code="invalid_image",
        ) from exc

    if not image_bytes:
        raise AppError(
            "Image payload is empty.",
            status_code=400,
            code="invalid_image",
        )

    if len(image_bytes) > MAX_GARMENT_IMAGE_BYTES:
        raise AppError(
            "Image exceeds the maximum allowed size of 4 MB.",
            status_code=413,
            code="image_too_large",
            details={"max_bytes": MAX_GARMENT_IMAGE_BYTES},
        )

    if mime_type == "image/jpeg" and not image_bytes.startswith(_JPEG_MAGIC):
        raise AppError(
            "File content does not match declared JPEG image type.",
            status_code=400,
            code="invalid_image_type",
        )
    if mime_type == "image/png" and not image_bytes.startswith(_PNG_MAGIC):
        raise AppError(
            "File content does not match declared PNG image type.",
            status_code=400,
            code="invalid_image_type",
        )

    return image_bytes


def _manual_fallback(
    reason: str,
    *,
    filename: str | None = None,
    model_name: str | None = None,
) -> GarmentAnalysisResponse:
    return GarmentAnalysisResponse(
        image_ref=filename,
        opening_type=None,
        closure_type=None,
        neckline_type=None,
        stretch=None,
        field_confidence=None,
        user_confirmed=False,
        estimated_measurements_cm=None,
        missing_information=list(CORE_DETECTED_FIELDS),
        uncertainty=UncertaintyLevel.HIGH,
        notes=(
            "Automatic detection unavailable. Please enter or confirm garment "
            "attributes and measurements manually."
        ),
        analysis_source="manual_fallback",
        manual_entry_required=True,
        fallback_reason=reason,
        model_name=model_name,
    )


def _uncertainty_for_missing_count(missing_count: int) -> UncertaintyLevel:
    if missing_count == 0:
        return UncertaintyLevel.LOW
    if missing_count <= 2:
        return UncertaintyLevel.MEDIUM
    return UncertaintyLevel.HIGH


def _parse_gemini_json(
    response_json: dict[str, Any],
    *,
    filename: str | None,
    model_name: str,
) -> GarmentAnalysisResponse:
    try:
        candidates = response_json["candidates"]
        parts = candidates[0]["content"]["parts"]
        text = next(part["text"] for part in parts if isinstance(part.get("text"), str))
        parsed = json.loads(text)
    except (KeyError, IndexError, StopIteration, TypeError, json.JSONDecodeError) as exc:
        logger.warning("Failed to extract structured JSON from Gemini response: %s", exc)
        return _manual_fallback(
            "Could not parse structured attributes from Gemini response. Enter details manually.",
            filename=filename,
            model_name=model_name,
        )

    if not isinstance(parsed, dict):
        return _manual_fallback(
            "Gemini returned an unexpected payload shape. Enter details manually.",
            filename=filename,
            model_name=model_name,
        )

    raw_confidence = parsed.get("field_confidence")
    cleaned_confidence: dict[str, float] | None = None
    if isinstance(raw_confidence, dict):
        cleaned_confidence = {}
        for field_name in CORE_DETECTED_FIELDS:
            score = raw_confidence.get(field_name)
            if score is not None:
                cleaned_confidence[field_name] = score

    # Validate strictly against ReferenceGarmentAnalysis schema.
    # Measurements are ALWAYS None — never guessed from the photo.
    candidate_payload: dict[str, Any] = {
        "image_ref": filename,
        "opening_type": parsed.get("opening_type"),
        "closure_type": parsed.get("closure_type"),
        "neckline_type": parsed.get("neckline_type"),
        "stretch": parsed.get("stretch"),
        "field_confidence": cleaned_confidence,
        "user_confirmed": False,
        "estimated_measurements_cm": None,
    }
    try:
        validated = ReferenceGarmentAnalysis.model_validate(candidate_payload)
    except ValidationError as exc:
        logger.warning("Gemini output failed ReferenceGarmentAnalysis validation: %s", exc)
        return _manual_fallback(
            "Gemini output did not match the garment schema. Enter details manually.",
            filename=filename,
            model_name=model_name,
        )

    # Coerce unsure (low-confidence) fields to None (unknown).
    final_fields: dict[str, Any] = {
        "opening_type": validated.opening_type,
        "closure_type": validated.closure_type,
        "neckline_type": validated.neckline_type,
        "stretch": validated.stretch,
    }
    missing: list[str] = []
    final_confidence = dict(validated.field_confidence) if validated.field_confidence else None
    for field_name in CORE_DETECTED_FIELDS:
        score = final_confidence.get(field_name) if final_confidence else None
        if score is not None and score < LOW_CONFIDENCE_UNKNOWN_THRESHOLD:
            final_fields[field_name] = None
        if final_fields[field_name] is None:
            missing.append(field_name)

    uncertainty = _uncertainty_for_missing_count(len(missing))
    return GarmentAnalysisResponse(
        image_ref=filename,
        opening_type=final_fields["opening_type"],
        closure_type=final_fields["closure_type"],
        neckline_type=final_fields["neckline_type"],
        stretch=final_fields["stretch"],
        field_confidence=final_confidence,
        user_confirmed=False,
        estimated_measurements_cm=None,
        missing_information=missing,
        uncertainty=uncertainty,
        notes=(
            "Review and confirm each detected attribute before evaluating. "
            "Measurements are never guessed from the photo."
        ),
        analysis_source="gemini",
        manual_entry_required=False,
        fallback_reason=None,
        model_name=model_name,
    )


def analyze_garment_image(
    *,
    image_base64: str,
    mime_type: str,
    filename: str | None = None,
    http_client: httpx.Client | None = None,
) -> GarmentAnalysisResponse:
    """Validate an uploaded JPEG/PNG and call Gemini, with manual-entry fallback."""
    image_bytes = decode_and_validate_image(image_base64, mime_type)

    api_key = (os.getenv("GEMINI_API_KEY") or "").strip() or None
    model_name = (os.getenv("GEMINI_MODEL") or settings.gemini_model).strip()
    base_url = (
        os.getenv("GEMINI_API_BASE_URL") or settings.gemini_api_base_url
    ).rstrip("/")
    timeout_seconds = settings.gemini_timeout_seconds

    if not api_key:
        logger.info("GEMINI_API_KEY not configured; returning manual entry fallback.")
        return _manual_fallback(
            "GEMINI_API_KEY is not configured. Enter garment details manually.",
            filename=filename,
            model_name=None,
        )

    encoded_clean = base64.b64encode(image_bytes).decode("ascii")
    url = f"{base_url}/models/{model_name}:generateContent"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": _ANALYSIS_PROMPT},
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": encoded_clean,
                        }
                    },
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0,
            "responseMimeType": "application/json",
            "responseSchema": _build_response_schema(),
        },
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    try:
        if http_client is not None:
            response = http_client.post(url, json=payload, headers=headers)
        else:
            with httpx.Client(timeout=timeout_seconds) as client:
                response = client.post(url, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        logger.warning("Gemini API request failed: %s", type(exc).__name__)
        return _manual_fallback(
            "Gemini API request failed. Enter garment details manually.",
            filename=filename,
            model_name=model_name,
        )

    if response.status_code != 200:
        logger.warning("Gemini API returned non-200 status: %s", response.status_code)
        return _manual_fallback(
            f"Gemini API returned status {response.status_code}. Enter garment details manually.",
            filename=filename,
            model_name=model_name,
        )

    try:
        response_json = response.json()
    except ValueError:
        logger.warning("Gemini API returned non-JSON body.")
        return _manual_fallback(
            "Gemini API returned invalid JSON. Enter garment details manually.",
            filename=filename,
            model_name=model_name,
        )

    return _parse_gemini_json(
        response_json,
        filename=filename,
        model_name=model_name,
    )
