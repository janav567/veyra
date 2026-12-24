"""Pydantic schemas for deterministic ranking and comparison (Task J5)."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import ESTIMATED_FIT_DISCLAIMER
from app.schemas.evaluation import EvaluationResponse
from app.schemas.garment import GarmentBase, GarmentListingBase
from app.schemas.profile import UserProfileBase
from app.schemas.recommendation import ReferenceGarmentAnalysis

ALTERATION_PREVIEW_NOTICE = (
    "Alteration preview shows the original garment; it is only valid if the "
    "change is hidden."
)


class CandidateListingInput(BaseModel):
    """Single garment + listing candidate shaped by existing contracts."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, max_length=64)
    garment: GarmentBase
    listing: GarmentListingBase


class RankingRequest(BaseModel):
    """Rank contract-shaped candidate listings against a profile and reference."""

    model_config = ConfigDict(extra="forbid")

    profile: UserProfileBase
    reference: ReferenceGarmentAnalysis
    candidates: list[CandidateListingInput] | None = None
    limit: int = Field(default=10, ge=1, le=50)


class RankedListingItem(BaseModel):
    """One evaluated listing with style similarity, unknown flags, and exclusion status."""

    model_config = ConfigDict(extra="forbid")

    id: str
    garment: GarmentBase
    listing: GarmentListingBase
    evaluation: EvaluationResponse

    style_similarity_score: float = Field(..., ge=0.0, le=1.0)
    style_similarity_reasons: list[str] = Field(default_factory=list)
    total_cost_inr: Decimal | None = Field(default=None, ge=0)

    has_unknowns: bool = False
    unknown_flags: list[str] = Field(default_factory=list)

    excluded: bool = False
    exclusion_reasons: list[str] = Field(default_factory=list)

    alteration_preview_note: str | None = None


class RankingResponse(BaseModel):
    """Ranked recommendations plus excluded options returned with reasons."""

    model_config = ConfigDict(extra="forbid")

    using_sample_fixtures: bool
    recommendations: list[RankedListingItem] = Field(default_factory=list)
    excluded: list[RankedListingItem] = Field(default_factory=list)
    alteration_preview_notice: str = ALTERATION_PREVIEW_NOTICE
    disclaimer: str = ESTIMATED_FIT_DISCLAIMER
