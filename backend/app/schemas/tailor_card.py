from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ModificationDifficulty, UncertaintyLevel


class OriginalGarmentRef(BaseModel):
    """Reference to either a catalogue garment or a user wardrobe item."""

    model_config = ConfigDict(extra="forbid")

    garment_id: str | None = Field(default=None, min_length=1, max_length=36)
    wardrobe_item_id: str | None = Field(default=None, min_length=1, max_length=36)
    name: str = Field(..., min_length=1, max_length=200)
    image_ref: str | None = Field(default=None, max_length=500)
    size_label: str | None = Field(default=None, max_length=40)


class TailorModificationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, max_length=160)
    instruction: str = Field(..., min_length=1, max_length=1200)
    difficulty: ModificationDifficulty
    relevant_measurements_cm: dict[str, float] | None = None
    estimated_cost_min_inr: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    estimated_cost_max_inr: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_cost_range(self) -> "TailorModificationItem":
        if (
            self.estimated_cost_min_inr is not None
            and self.estimated_cost_max_inr is not None
            and self.estimated_cost_min_inr > self.estimated_cost_max_inr
        ):
            raise ValueError(
                "estimated_cost_min_inr cannot exceed estimated_cost_max_inr."
            )
        return self


class TailorCardCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_garment: OriginalGarmentRef
    profile_id: str | None = Field(default=None, min_length=1, max_length=36)
    identified_difficulties: list[str] = Field(default_factory=list)
    suggested_modifications: list[TailorModificationItem] = Field(default_factory=list)
    relevant_measurements_cm: dict[str, float] | None = None
    estimated_total_cost_min_inr: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    estimated_total_cost_max_inr: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    currency: Literal["INR"] = "INR"
    tailor_review_instructions: str = Field(
        default=(
            "Confirm actual garment seam allowances, fabric behaviour, and user "
            "comfort preferences in person before cutting or altering."
        ),
        min_length=1,
        max_length=1500,
    )
    missing_information: list[str] = Field(default_factory=list)
    uncertainty: UncertaintyLevel = UncertaintyLevel.MEDIUM

    @model_validator(mode="after")
    def validate_total_cost_range(self) -> "TailorCardCreateRequest":
        if (
            self.estimated_total_cost_min_inr is not None
            and self.estimated_total_cost_max_inr is not None
            and self.estimated_total_cost_min_inr > self.estimated_total_cost_max_inr
        ):
            raise ValueError(
                "estimated_total_cost_min_inr cannot exceed estimated_total_cost_max_inr."
            )
        return self


class TailorCardRead(TailorCardCreateRequest):
    card_id: str
    requires_professional_review: Literal[True] = True
    created_at: datetime
