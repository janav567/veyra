"""Shared Pydantic request/response schemas and API contracts."""

from app.schemas.analysis import (
    GarmentAnalysisRequest,
    GarmentAnalysisResponse,
    MAX_GARMENT_IMAGE_BYTES,
)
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
from app.schemas.ranking import (
    ALTERATION_PREVIEW_NOTICE,
    CandidateListingInput,
    RankedListingItem,
    RankingRequest,
    RankingResponse,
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
from app.schemas.try_on_api import (
    AI_TRYON_PREVIEW_LABEL,
    TryOnConfigResponse,
    TryOnResultResponse,
    TryOnUploadRequest,
)
from app.schemas.wardrobe import (
    WardrobeItemBase,
    WardrobeItemCreate,
    WardrobeItemRead,
    WardrobeItemUpdate,
)

__all__ = [
    "AI_TRYON_PREVIEW_LABEL",
    "ALTERATION_PREVIEW_NOTICE",
    "BodyMeasurementsCm",
    "BudgetEvaluation",
    "CandidateListingInput",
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
    "GarmentAnalysisRequest",
    "GarmentAnalysisResponse",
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
    "MAX_GARMENT_IMAGE_BYTES",
    "OriginalGarmentRef",
    "RankedListingItem",
    "RankingRequest",
    "RankingResponse",
    "RecommendationRequest",
    "RecommendationResponse",
    "ReferenceGarmentAnalysis",
    "SizeDimensionEvaluation",
    "SizeEvaluation",
    "SuggestedAlteration",
    "TailorCardCreateRequest",
    "TailorCardRead",
    "TailorModificationItem",
    "TryOnConfigResponse",
    "TryOnError",
    "TryOnRequest",
    "TryOnResponse",
    "TryOnResultResponse",
    "TryOnUploadRequest",
    "UserProfileBase",
    "UserProfileCreate",
    "UserProfileRead",
    "UserProfileUpdate",
    "WardrobeItemBase",
    "WardrobeItemCreate",
    "WardrobeItemRead",
    "WardrobeItemUpdate",
]
