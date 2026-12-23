"""Shared Pydantic request/response schemas and API contracts."""

from app.schemas.common import (
    BodyMeasurementsCm,
    ESTIMATED_FIT_DISCLAIMER,
    ErrorDetail,
    ErrorResponse,
    GarmentMeasurementsCm,
    ImageReference,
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
    "CompatibilityAssessment",
    "DatabaseHealthResponse",
    "ESTIMATED_FIT_DISCLAIMER",
    "ErrorDetail",
    "ErrorResponse",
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
