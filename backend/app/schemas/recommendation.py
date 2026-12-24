from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import (
    AccessibilityFeature,
    BudgetStatus,
    ClosurePosition,
    ClosureType,
    CompatibilityLevel,
    DressingStatus,
    FitType,
    GarmentCategory,
    ModificationDifficulty,
    NecklineType,
    OpeningType,
    RecommendationChannel,
    SizeFitStatus,
    StretchLevel,
    UncertaintyLevel,
)
from app.schemas.common import ESTIMATED_FIT_DISCLAIMER, GarmentMeasurementsCm
from app.schemas.profile import UserProfileBase


class ReferenceGarmentAnalysis(BaseModel):
    """Structured analysis of a reference garment (image or catalogue record)."""

    model_config = ConfigDict(extra="forbid")

    image_ref: str | None = None
    source_garment_id: str | None = None
    category: GarmentCategory | None = None
    colour: str | None = None
    material: str | None = None
    style: str | None = None
    occasion: str | None = None
    fit_type: FitType | None = None
    stretch: StretchLevel | None = None
    closure_type: ClosureType | None = None
    closure_position: ClosurePosition | None = None
    opening_type: OpeningType | None = None
    neckline_type: NecklineType | None = None
    field_confidence: dict[str, float] | None = None
    user_confirmed: bool | None = None
    accessibility_features: list[AccessibilityFeature] | None = None
    estimated_measurements_cm: GarmentMeasurementsCm | None = None
    missing_information: list[str] = Field(default_factory=list)
    uncertainty: UncertaintyLevel = UncertaintyLevel.HIGH
    notes: str | None = None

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


class CompatibilityAssessment(BaseModel):
    """Estimated compatibility score and explanation for one dimension.

    `score` is None when required information is missing (distinct from 0).
    """

    model_config = ConfigDict(extra="forbid")

    score: float | None = Field(default=None, ge=0, le=100)
    level: CompatibilityLevel
    is_estimate: Literal[True] = True
    explanation: str
    positive_factors: list[str] = Field(default_factory=list)
    challenges: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    uncertainty: UncertaintyLevel = UncertaintyLevel.MEDIUM


class SuggestedAlteration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, max_length=160)
    description: str = Field(..., min_length=1, max_length=1000)
    difficulty: ModificationDifficulty
    estimated_cost_inr: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    relevant_measurements_cm: dict[str, float] | None = None
    requires_tailor_review: bool = True


class GarmentRecommendationItem(BaseModel):
    """Single recommendation across retail, resale, rental, or adaptation."""

    model_config = ConfigDict(extra="forbid")

    garment_id: str | None = None
    listing_id: str | None = None
    wardrobe_item_id: str | None = None
    channel: RecommendationChannel
    title: str
    recommended_size: str | None = None
    price_inr: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    currency: Literal["INR"] = "INR"

    is_closest_yes: bool = False
    closest_yes_summary: str | None = None

    size_compatibility: CompatibilityAssessment
    accessibility_compatibility: CompatibilityAssessment
    budget_compatibility: CompatibilityAssessment
    style_compatibility: CompatibilityAssessment
    overall_compatibility: CompatibilityAssessment

    # Additive directional evaluation statuses & flat reasons (Task J1)
    size_status: SizeFitStatus | None = None
    dressing_status: DressingStatus | None = None
    budget_status: BudgetStatus | None = None
    reasons: list[str] = Field(default_factory=list)

    suggested_alterations: list[SuggestedAlteration] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    uncertainty: UncertaintyLevel = UncertaintyLevel.MEDIUM
    disclaimer: str = ESTIMATED_FIT_DISCLAIMER


class RecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile_id: str | None = Field(default=None, min_length=1, max_length=36)
    inline_profile: UserProfileBase | None = None
    reference_garment_id: str | None = Field(default=None, min_length=1, max_length=36)
    reference_image_ref: str | None = Field(default=None, min_length=1, max_length=500)
    reference_analysis: ReferenceGarmentAnalysis | None = None
    channels: list[RecommendationChannel] = Field(
        default_factory=lambda: list(RecommendationChannel)
    )
    max_budget_inr: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    include_adaptations: bool = True
    limit: int = Field(default=12, ge=1, le=50)

    @model_validator(mode="after")
    def validate_reference_source(self) -> "RecommendationRequest":
        if not any(
            [
                self.reference_garment_id,
                self.reference_image_ref,
                self.reference_analysis,
            ]
        ):
            raise ValueError(
                "Provide at least one reference source: reference_garment_id, "
                "reference_image_ref, or reference_analysis."
            )
        return self


class RecommendationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str
    reference_analysis: ReferenceGarmentAnalysis
    recommendations: list[GarmentRecommendationItem] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    uncertainty: UncertaintyLevel = UncertaintyLevel.MEDIUM
    fit_disclaimer: str = ESTIMATED_FIT_DISCLAIMER
