"""Shared Pydantic request/response schemas and API contracts."""

from app.schemas.common import (
    BodyMeasurementsCm,
    ESTIMATED_FIT_DISCLAIMER,
    ErrorDetail,
    ErrorResponse,
    GarmentMeasurementsCm,
    ImageReference,
)
from app.schemas.evaluation import (
    BudgetEvaluation,
    DressingCheck,
    DressingEvaluation,
    EvaluationRequest,
    EvaluationResponse,
    SizeDimensionEvaluation,
    SizeEvaluation,
)
from app.schemas.garment import (
    GarmentBase,
    GarmentCreate,
    GarmentListingBase,
    GarmentListingCreate,
    GarmentListingRead,
    GarmentRead,
    GarmentWithListingsRead,
)
from app.schemas.health import DatabaseHealthResponse, HealthResponse
from app.schemas.profile import (
    UserProfileBase,
    UserProfileCreate,
    UserProfileRead,
    UserProfileUpdate,
)
from app.schemas.recommendation import (
    CompatibilityAssessment,
    GarmentRecommendationItem,
    RecommendationRequest,
    RecommendationResponse,
    ReferenceGarmentAnalysis,
    SuggestedAlteration,
)
from app.schemas.tailor_card import (
    OriginalGarmentRef,
    TailorCardCreateRequest,
    TailorCardRead,
    TailorModificationItem,
)
from app.schemas.try_on import TryOnError, TryOnRequest, TryOnResponse
from app.schemas.wardrobe import (
    WardrobeItemBase,
    WardrobeItemCreate,
    WardrobeItemRead,
    WardrobeItemUpdate,
)

__all__ = [
    "BodyMeasurementsCm",
    "BudgetEvaluation",
    "CompatibilityAssessment",
    "DatabaseHealthResponse",
    "DressingCheck",
    "DressingEvaluation",
    "ESTIMATED_FIT_DISCLAIMER",
    "ErrorDetail",
    "ErrorResponse",
    "EvaluationRequest",
    "EvaluationResponse",
    "GarmentBase",
    "GarmentCreate",
    "GarmentListingBase",
    "GarmentListingCreate",
    "GarmentListingRead",
    "GarmentMeasurementsCm",
    "GarmentRead",
    "GarmentRecommendationItem",
    "GarmentWithListingsRead",
    "HealthResponse",
    "ImageReference",
    "OriginalGarmentRef",
    "RecommendationRequest",
    "RecommendationResponse",
    "ReferenceGarmentAnalysis",
    "SizeDimensionEvaluation",
    "SizeEvaluation",
    "SuggestedAlteration",
    "TailorCardCreateRequest",
    "TailorCardRead",
    "TailorModificationItem",
    "TryOnError",
    "TryOnRequest",
    "TryOnResponse",
    "UserProfileBase",
    "UserProfileCreate",
    "UserProfileRead",
    "UserProfileUpdate",
    "WardrobeItemBase",
    "WardrobeItemCreate",
    "WardrobeItemRead",
    "WardrobeItemUpdate",
]
