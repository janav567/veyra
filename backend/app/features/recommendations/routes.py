"""Routes for deterministic evaluation and recommendations."""

from fastapi import APIRouter

from app.engines.evaluation import evaluate_garment_listing
from app.schemas.evaluation import EvaluationRequest, EvaluationResponse

router = APIRouter(tags=["recommendations"])


@router.post("/evaluate", response_model=EvaluationResponse)
def evaluate_endpoint(payload: EvaluationRequest) -> EvaluationResponse:
    """Deterministically evaluate a profile + upper-body garment + listing.

    Accepts the dressing profile inline (never persisted to SQLite).
    """
    return evaluate_garment_listing(
        profile=payload.profile,
        garment=payload.garment,
        listing=payload.listing,
    )
