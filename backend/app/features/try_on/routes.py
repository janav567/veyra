"""Routes for virtual try-on integration (Task J4)."""

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from app.features.try_on.service import (
    get_public_tryon_config,
    get_tryon_job,
    get_tryon_result_file,
    run_tryon,
)
from app.schemas.try_on_api import (
    TryOnConfigResponse,
    TryOnResultResponse,
    TryOnUploadRequest,
)

router = APIRouter(prefix="/try-on", tags=["try-on"])


def _visitor_identifier(request: Request) -> str:
    header_id = (request.headers.get("X-Visitor-Id") or "").strip()
    if header_id:
        return header_id[:128]
    if request.client and request.client.host:
        return request.client.host
    return "anonymous"


@router.get("/config", response_model=TryOnConfigResponse)
def tryon_config_endpoint(request: Request) -> TryOnConfigResponse:
    """Return public non-secret try-on mode and remaining daily caps."""
    return get_public_tryon_config(visitor_id=_visitor_identifier(request))


@router.post("", response_model=TryOnResultResponse)
def create_tryon_endpoint(
    payload: TryOnUploadRequest,
    request: Request,
) -> TryOnResultResponse:
    """Run or return a cached virtual try-on (mock mode supported via MOCK_TRYON)."""
    return run_tryon(
        person_image_base64=payload.person_image_base64,
        person_mime_type=payload.person_mime_type,
        garment_image_base64=payload.garment_image_base64,
        garment_mime_type=payload.garment_mime_type,
        garment_image_ref=payload.garment_image_ref,
        title=payload.title,
        garment_id=payload.garment_id,
        consent_confirmed=payload.consent_confirmed,
        adult_confirmation=payload.adult_confirmation,
        visitor_id=_visitor_identifier(request),
    )


@router.get("/{job_id}", response_model=TryOnResultResponse)
def get_tryon_endpoint(job_id: str) -> TryOnResultResponse:
    """Fetch status and metadata for a stored try-on job."""
    return get_tryon_job(job_id)


@router.get("/{job_id}/result")
def get_tryon_result_endpoint(job_id: str) -> FileResponse:
    """Stream the locally saved try-on preview bytes intact."""
    path, media_type = get_tryon_result_file(job_id)
    return FileResponse(path, media_type=media_type)
