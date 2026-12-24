"""Pydantic request and response schemas for deterministic garment evaluation."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    BudgetStatus,
    DressingStatus,
    SizeFitStatus,
    UncertaintyLevel,
)
from app.schemas.common import ESTIMATED_FIT_DISCLAIMER
from app.schemas.garment import GarmentBase, GarmentListingBase
from app.schemas.profile import UserProfileBase
from app.schemas.recommendation import SuggestedAlteration


class EvaluationRequest(BaseModel):
    """Inline evaluation request: dressing profile + garment + listing.

    Per Task J1 privacy policy, the dressing profile (including implanted_device)
    is sent per request and is never persisted to SQLite.
    """

    model_config = ConfigDict(extra="forbid")

    profile: UserProfileBase
    garment: GarmentBase
    listing: GarmentListingBase


class SizeDimensionEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dimension: Literal["chest", "waist", "shoulder"]
    body_cm: float | None = None
    garment_cm: float | None = None
    ease_cm: float | None = None
    status: SizeFitStatus
    reason: str


class SizeEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: SizeFitStatus
    evaluated_size_label: str | None = None
    dimensions: list[SizeDimensionEvaluation] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)


class DressingCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    factor: Literal[
        "safety",
        "closure",
        "closure_position",
        "opening",
        "neckline",
        "stretch",
    ]
    status: DressingStatus
    applies_to: list[str] = Field(default_factory=list)
    reason: str


class DressingEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: DressingStatus
    checks: list[DressingCheck] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)


class BudgetEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: BudgetStatus
    currency: Literal["INR"] = "INR"
    is_rental: bool = False
    base_price_inr: Decimal | None = Field(default=None, ge=0)
    estimated_alteration_cost_inr: Decimal = Field(default=Decimal("0.00"), ge=0)
    total_cost_inr: Decimal | None = Field(default=None, ge=0)
    budget_limit_inr: Decimal | None = Field(default=None, ge=0)
    budget_source: Literal["budget_max_inr", "rental_budget_max_inr"] | None = None
    security_deposit_inr: Decimal | None = Field(default=None, ge=0)
    reasons: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)


class EvaluationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    size_status: SizeFitStatus
    dressing_status: DressingStatus
    budget_status: BudgetStatus

    size: SizeEvaluation
    dressing: DressingEvaluation
    alterations_allowed: bool
    suggested_alterations: list[SuggestedAlteration] = Field(default_factory=list)
    budget: BudgetEvaluation

    reasons: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    uncertainty: UncertaintyLevel = UncertaintyLevel.MEDIUM
    is_estimate: Literal[True] = True
    disclaimer: str = ESTIMATED_FIT_DISCLAIMER
