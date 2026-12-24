"""Routes for garment photo analysis (Task J3)."""

from fastapi import APIRouter

from app.features.analysis.service import analyze_garment_image
from app.schemas.analysis import GarmentAnalysisRequest, GarmentAnalysisResponse

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post("/garment", response_model=GarmentAnalysisResponse)
def analyze_garment_endpoint(
    payload: GarmentAnalysisRequest,
) -> GarmentAnalysisResponse:
    """Analyze a JPEG/PNG garment photo (max 4 MB) via Gemini with manual fallback.

    Returns detected opening, closure, neckline, stretch, and per-field confidence.
    Measurements are never guessed from the photo.
    """
    return analyze_garment_image(
        image_base64=payload.image_base64,
        mime_type=payload.mime_type,
        filename=payload.filename,
    )
