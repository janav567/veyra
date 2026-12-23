from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ESTIMATED_FIT_DISCLAIMER = (
    "Compatibility scores and fit notes are AI/rule-based estimates based on "
    "available data and are not a guarantee of physical fit or comfort."
)

MeasurementCm = Field(default=None, gt=0, le=300)


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class BodyMeasurementsCm(BaseModel):
    """User body measurements in centimetres. All values are optional (None = unknown)."""

    model_config = ConfigDict(extra="forbid")

    height_cm: float | None = MeasurementCm
    chest_cm: float | None = MeasurementCm
    bust_cm: float | None = MeasurementCm
    waist_cm: float | None = MeasurementCm
    hip_cm: float | None = MeasurementCm
    shoulder_cm: float | None = MeasurementCm
    sleeve_length_cm: float | None = MeasurementCm
    torso_length_cm: float | None = MeasurementCm
    inseam_cm: float | None = MeasurementCm
    neck_cm: float | None = MeasurementCm
    armhole_cm: float | None = MeasurementCm
    wrist_cm: float | None = MeasurementCm
    thigh_cm: float | None = MeasurementCm


class GarmentMeasurementsCm(BaseModel):
    """Actual garment measurements in centimetres. None means not measured/unknown."""

    model_config = ConfigDict(extra="forbid")

    chest_cm: float | None = MeasurementCm
    waist_cm: float | None = MeasurementCm
    hip_cm: float | None = MeasurementCm
    shoulder_cm: float | None = MeasurementCm
    sleeve_length_cm: float | None = MeasurementCm
    garment_length_cm: float | None = MeasurementCm
    inseam_cm: float | None = MeasurementCm
    neck_cm: float | None = MeasurementCm
    rise_cm: float | None = MeasurementCm
    armhole_cm: float | None = MeasurementCm
    hem_width_cm: float | None = MeasurementCm


class ImageReference(BaseModel):
    """Reference to a local upload, stored asset, or image URL."""

    model_config = ConfigDict(extra="forbid")

    ref: str = Field(..., min_length=1, max_length=500)
    alt_text: str | None = Field(default=None, max_length=240)
    is_primary: bool = False


class CurrencyCode(BaseModel):
    currency: Literal["INR"] = "INR"
