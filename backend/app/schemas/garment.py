from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import (
    AccessibilityFeature,
    AvailabilityStatus,
    ChannelType,
    ClosurePosition,
    ClosureType,
    FitType,
    GarmentCategory,
    GarmentCondition,
    ListingRoute,
    NecklineType,
    OpeningType,
    StretchLevel,
)
from app.schemas.common import GarmentMeasurementsCm


class GarmentListingBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    channel: ChannelType
    route: ListingRoute | None = None
    alterations_allowed: bool | None = None
    is_sample: bool = False
    seller_name: str | None = Field(default=None, max_length=140)
    listing_url: str | None = Field(default=None, max_length=500)
    currency: Literal["INR"] = "INR"
    purchase_price_inr: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    rental_price_inr: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    rental_duration_days: int | None = Field(default=None, ge=1, le=365)
    security_deposit_inr: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    condition: GarmentCondition | None = None
    size_label: str | None = Field(default=None, max_length=40)
    availability_status: AvailabilityStatus = AvailabilityStatus.AVAILABLE
    stock_quantity: int | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_channel_pricing(self) -> "GarmentListingBase":
        if self.channel == ChannelType.RENTAL:
            if self.purchase_price_inr is not None and self.rental_price_inr is None:
                raise ValueError(
                    "Rental listings must specify rental_price_inr instead of purchase_price_inr only."
                )
        else:
            if self.rental_duration_days is not None or self.security_deposit_inr is not None:
                raise ValueError(
                    "rental_duration_days and security_deposit_inr apply only to rental listings."
                )
        return self


class GarmentListingCreate(GarmentListingBase):
    garment_id: str | None = Field(default=None, min_length=1, max_length=36)


class GarmentListingRead(GarmentListingBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    garment_id: str
    created_at: datetime
    updated_at: datetime


class GarmentBase(BaseModel):
    """Canonical garment schema.

    Unknown values use None; confirmed absent/negative values use False or [].
    """

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: GarmentCategory
    brand: str | None = Field(default=None, max_length=120)
    images: list[str] | None = None
    colour: str | None = Field(default=None, max_length=80)
    material: str | None = Field(default=None, max_length=160)
    style: str | None = Field(default=None, max_length=100)
    occasion: str | None = Field(default=None, max_length=100)
    available_sizes: list[str] | None = None
    measurements_cm: dict[str, GarmentMeasurementsCm] | None = None
    stretch: StretchLevel | None = None
    fit_type: FitType | None = None
    closure_type: ClosureType | None = None
    closure_position: ClosurePosition | None = None
    opening_type: OpeningType | None = None
    neckline_type: NecklineType | None = None
    field_confidence: dict[str, float] | None = None
    user_confirmed: bool | None = None
    accessibility_features: list[AccessibilityFeature] | None = None
    is_adaptive: bool | None = None
    has_tag_free_finish: bool | None = None
    is_seated_fit_friendly: bool | None = None

    @field_validator("images")
    @classmethod
    def validate_images(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        for item in value:
            if not item or not item.strip():
                raise ValueError("Image references must be non-empty strings.")
        return [item.strip() for item in value]

    @field_validator("field_confidence")
    @classmethod
    def validate_field_confidence(
        cls, value: dict[str, float] | None
    ) -> dict[str, float] | None:
        if value is None:
            return None
        for field_name, score in value.items():
            if not (0.0 <= score <= 1.0):
                raise ValueError(
                    f"Confidence score for '{field_name}' must be between 0.0 and 1.0."
                )
        return value

    @field_validator("available_sizes")
    @classmethod
    def validate_sizes(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned = [size.strip() for size in value if size and size.strip()]
        if len(cleaned) != len(value):
            raise ValueError("Size labels must be non-empty strings.")
        return cleaned


class GarmentCreate(GarmentBase):
    listings: list[GarmentListingBase] | None = None


class GarmentRead(GarmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


class GarmentWithListingsRead(GarmentRead):
    listings: list[GarmentListingRead] = Field(default_factory=list)
    available_channels: list[ChannelType] = Field(default_factory=list)

    @model_validator(mode="after")
    def populate_available_channels(self) -> "GarmentWithListingsRead":
        if not self.available_channels and self.listings:
            channels = {
                listing.channel
                for listing in self.listings
                if listing.availability_status == AvailabilityStatus.AVAILABLE
            }
            self.available_channels = sorted(channels, key=lambda ch: ch.value)
        return self
