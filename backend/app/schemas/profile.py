from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import (
    AccessibilityFeature,
    ChannelType,
    ClosureType,
    FitType,
)
from app.schemas.common import BodyMeasurementsCm


class UserProfileBase(BaseModel):
    """User fit, style, budget (INR), and practical dressing preferences.

    All fields are optional. Users are never asked to disclose medical
    conditions or disabilities.
    """

    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, max_length=120)
    measurements_cm: BodyMeasurementsCm | None = None
    preferred_fit: FitType | None = None
    preferred_styles: list[str] | None = None
    preferred_colours: list[str] | None = None
    currency: Literal["INR"] = "INR"
    budget_min_inr: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    budget_max_inr: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    rental_budget_max_inr: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    preferred_channels: list[ChannelType] | None = None
    preferred_closures: list[ClosureType] | None = None
    avoided_closures: list[ClosureType] | None = None
    accessibility_preferences: list[AccessibilityFeature] | None = None
    requires_dressing_assistance: bool | None = None
    dressing_assistance_notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_budget_range(self) -> "UserProfileBase":
        if (
            self.budget_min_inr is not None
            and self.budget_max_inr is not None
            and self.budget_min_inr > self.budget_max_inr
        ):
            raise ValueError("budget_min_inr cannot be greater than budget_max_inr.")
        return self


class UserProfileCreate(UserProfileBase):
    pass


class UserProfileUpdate(UserProfileBase):
    pass


class UserProfileRead(UserProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime
