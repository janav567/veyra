from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import (
    AccessibilityFeature,
    ClosurePosition,
    ClosureType,
    FitType,
    GarmentCategory,
    GarmentCondition,
    StretchLevel,
)
from app.schemas.common import GarmentMeasurementsCm


class WardrobeItemBase(BaseModel):
    """Schema for garments already owned by the user."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: GarmentCategory | None = None
    brand: str | None = Field(default=None, max_length=120)
    source_garment_id: str | None = Field(default=None, min_length=1, max_length=36)
    images: list[str] | None = None
    colour: str | None = Field(default=None, max_length=80)
    material: str | None = Field(default=None, max_length=160)
    style: str | None = Field(default=None, max_length=100)
    occasion: str | None = Field(default=None, max_length=100)
    size_label: str | None = Field(default=None, max_length=40)
    measurements_cm: GarmentMeasurementsCm | None = None
    stretch: StretchLevel | None = None
    fit_type: FitType | None = None
    closure_type: ClosureType | None = None
    closure_position: ClosurePosition | None = None
    accessibility_features: list[AccessibilityFeature] | None = None
    condition: GarmentCondition | None = None
    open_to_alteration: bool | None = None
    alteration_preferences: list[str] | None = None
    alteration_notes: str | None = Field(default=None, max_length=1000)

    @field_validator("images")
    @classmethod
    def validate_images(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        for item in value:
            if not item or not item.strip():
                raise ValueError("Image references must be non-empty strings.")
        return [item.strip() for item in value]


class WardrobeItemCreate(WardrobeItemBase):
    profile_id: str = Field(..., min_length=1, max_length=36)


class WardrobeItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: GarmentCategory | None = None
    brand: str | None = Field(default=None, max_length=120)
    images: list[str] | None = None
    colour: str | None = Field(default=None, max_length=80)
    material: str | None = Field(default=None, max_length=160)
    style: str | None = Field(default=None, max_length=100)
    occasion: str | None = Field(default=None, max_length=100)
    size_label: str | None = Field(default=None, max_length=40)
    measurements_cm: GarmentMeasurementsCm | None = None
    stretch: StretchLevel | None = None
    fit_type: FitType | None = None
    closure_type: ClosureType | None = None
    closure_position: ClosurePosition | None = None
    accessibility_features: list[AccessibilityFeature] | None = None
    condition: GarmentCondition | None = None
    open_to_alteration: bool | None = None
    alteration_preferences: list[str] | None = None
    alteration_notes: str | None = Field(default=None, max_length=1000)


class WardrobeItemRead(WardrobeItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    profile_id: str
    created_at: datetime
    updated_at: datetime
