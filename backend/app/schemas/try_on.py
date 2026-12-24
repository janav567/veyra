from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import TryOnStatus


class TryOnError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    retryable: bool = False


class TryOnRequest(BaseModel):
    """Provider-agnostic virtual try-on request contract.

    Does not assume Clothsy's external API payload format.
    """

    model_config = ConfigDict(extra="forbid")

    person_image_ref: str = Field(..., min_length=1, max_length=500)
    garment_image_ref: str = Field(..., min_length=1, max_length=500)
    garment_id: str | None = Field(default=None, min_length=1, max_length=36)
    consent_confirmed: bool
    adult_confirmation: bool
    consent_timestamp: datetime | None = None
    cache_key: str | None = Field(default=None, min_length=1, max_length=256)

    @model_validator(mode="after")
    def validate_consent(self) -> "TryOnRequest":
        if not self.consent_confirmed:
            raise ValueError("Explicit user consent is required for virtual try-on.")
        if not self.adult_confirmation:
            raise ValueError(
                "Virtual try-on is restricted to photos of consenting adults."
            )
        return self


class TryOnResponse(BaseModel):
    """Provider-agnostic virtual try-on job response contract."""

    model_config = ConfigDict(extra="forbid")

    job_id: str
    status: TryOnStatus
    person_image_ref: str
    garment_image_ref: str
    garment_id: str | None = None
    generated_image_ref: str | None = None
    saved_result_path: str | None = Field(default=None, max_length=500)
    cache_key: str | None = Field(default=None, max_length=256)
    provider_status_note: str | None = None
    error: TryOnError | None = None
    created_at: datetime
    updated_at: datetime
