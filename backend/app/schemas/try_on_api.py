"""Additive Pydantic schemas for the Clothsy AI try-on API (Tasks J4, F5)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.try_on import TryOnResponse

AI_TRYON_PREVIEW_LABEL = "AI-generated appearance preview, not a fit check"


class TryOnUploadRequest(BaseModel):
    """Browser-to-backend virtual try-on request with JPEG/PNG images (max 4 MB each).

    Garment image may be supplied either as `garment_image_base64` +
    `garment_mime_type` OR as `garment_image_ref` pointing to a committed
    `sample-images/` file.
    """

    model_config = ConfigDict(extra="forbid")

    person_image_base64: str = Field(..., min_length=1)
    person_mime_type: Literal["image/jpeg", "image/png"]
    garment_image_base64: str | None = Field(default=None, min_length=1)
    garment_mime_type: Literal["image/jpeg", "image/png"] | None = None
    garment_image_ref: str | None = Field(default=None, min_length=1, max_length=255)
    title: str = Field(..., min_length=1, max_length=120)
    garment_id: str | None = Field(default=None, min_length=1, max_length=36)
    consent_confirmed: bool
    adult_confirmation: bool

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Garment title cannot be blank.")
        return cleaned

    @model_validator(mode="after")
    def validate_consent_and_garment_source(self) -> "TryOnUploadRequest":
        if not self.consent_confirmed:
            raise ValueError("Explicit consent is required for virtual try-on.")
        if not self.adult_confirmation:
            raise ValueError(
                "Please confirm that the photo shows a consenting adult."
            )
        has_base64 = bool(self.garment_image_base64 and self.garment_mime_type)
        has_ref = bool(self.garment_image_ref and self.garment_image_ref.strip())
        if not has_base64 and not has_ref:
            raise ValueError(
                "Provide either garment_image_base64 + garment_mime_type or garment_image_ref."
            )
        return self


class TryOnResultResponse(TryOnResponse):
    """Extends TryOnResponse with caching, mock labelling, and AI preview metadata."""

    title: str
    is_mock: bool = False
    cached: bool = False
    ai_label: str = AI_TRYON_PREVIEW_LABEL
    result_url: str | None = None
    live_calls_remaining_today: int | None = None
    visitor_calls_remaining_today: int | None = None


class TryOnConfigResponse(BaseModel):
    """Public non-secret try-on configuration & remaining daily quotas."""

    model_config = ConfigDict(extra="forbid")

    mock_mode: bool
    daily_limit: int
    visitor_daily_limit: int
    daily_used: int
    daily_remaining: int
    visitor_used: int
    visitor_remaining: int
    ai_label: str = AI_TRYON_PREVIEW_LABEL
