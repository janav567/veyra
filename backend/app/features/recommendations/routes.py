"""Routes for deterministic evaluation and recommendations."""

from fastapi import APIRouter

from app.engines.evaluation import evaluate_garment_listing
from app.engines.ranking import rank_listings
from app.schemas.evaluation import EvaluationRequest, EvaluationResponse
from app.schemas.ranking import RankingRequest, RankingResponse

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


@router.post("/recommendations/rank", response_model=RankingResponse)
def rank_recommendations_endpoint(payload: RankingRequest) -> RankingResponse:
    """Evaluate, filter, flag unknowns, and rank listings (sample fixtures if omitted)."""
    return rank_listings(
        profile=payload.profile,
        reference=payload.reference,
        candidates=payload.candidates,
        limit=payload.limit,
    )
