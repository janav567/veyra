"""Pydantic request and response schemas for garment photo analysis (Task J3)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.recommendation import ReferenceGarmentAnalysis

MAX_GARMENT_IMAGE_BYTES = 4 * 1024 * 1024  # 4 MB


class GarmentAnalysisRequest(BaseModel):
    """JPEG or PNG garment photo submitted as base64 (max 4 MB decoded).

    Using JSON keeps the backend free of extra multipart dependencies while
    enforcing strict MIME, magic-byte, and decoded byte-length validation.
    """

    model_config = ConfigDict(extra="forbid")

    image_base64: str = Field(..., min_length=1)
    mime_type: Literal["image/jpeg", "image/png"]
    filename: str | None = Field(default=None, max_length=255)


class GarmentAnalysisResponse(ReferenceGarmentAnalysis):
    """Validated garment attribute analysis extending ReferenceGarmentAnalysis.

    Measurements are never guessed from the photo (`estimated_measurements_cm`
    is always `None`). When GEMINI_API_KEY is missing or the upstream call fails,
    the endpoint returns a clean manual-entry fallback with unknown fields.
    """

    analysis_source: Literal["gemini", "manual_fallback"] = "manual_fallback"
    manual_entry_required: bool = False
    fallback_reason: str | None = None
    model_name: str | None = None
