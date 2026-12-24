"""Listings query service for API routes and recommendation callers (Task N2).

Strictly handles querying, filtering, and image path resolution.
Contains no size, dressing, or ranking logic.
"""

from decimal import Decimal
from pathlib import Path
import re

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.database.seed import SAMPLE_IMAGES_DIR
from app.features.marketplace.schemas import ListingWithGarmentRead
from app.models.enums import AvailabilityStatus, GarmentCategory, ListingRoute
from app.models.garment import Garment, GarmentListing

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,120}$")

_IMAGE_MIME_TYPES = {
    ".svg": "image/svg+xml",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


def list_listings(
    db: Session,
    *,
    route: ListingRoute | None = None,
    category: GarmentCategory | None = None,
    max_price_inr: Decimal | None = None,
    available_only: bool = True,
) -> list[ListingWithGarmentRead]:
    """Query listings with optional route, category, and max_price_inr filters.

    Exposed as the single listings service function for both HTTP routes and
    the recommendation engine. Returns an empty list when no rows match.
    """
    query = (
        db.query(GarmentListing)
        .join(Garment, GarmentListing.garment_id == Garment.id)
        .options(joinedload(GarmentListing.garment))
    )

    if available_only:
        query = query.filter(
            GarmentListing.availability_status == AvailabilityStatus.AVAILABLE
        )
    if route is not None:
        query = query.filter(GarmentListing.route == route)
    if category is not None:
        query = query.filter(Garment.category == category)
    if max_price_inr is not None:
        effective_price = func.coalesce(
            GarmentListing.rental_price_inr,
            GarmentListing.purchase_price_inr,
        )
        query = query.filter(
            or_(
                GarmentListing.rental_price_inr.isnot(None),
                GarmentListing.purchase_price_inr.isnot(None),
            ),
            effective_price <= max_price_inr,
        )

    rows = query.order_by(GarmentListing.id.asc()).all()
    return [ListingWithGarmentRead.model_validate(row) for row in rows]


def get_listing_by_id(db: Session, listing_id: str) -> ListingWithGarmentRead:
    """Fetch a single listing and its garment data by listing ID."""
    cleaned = listing_id.strip()
    if not cleaned or not _SAFE_ID_RE.match(cleaned):
        raise AppError(
            "Invalid listing id format.",
            status_code=400,
            code="invalid_listing_id",
            details={"listing_id": listing_id},
        )

    row = (
        db.query(GarmentListing)
        .options(joinedload(GarmentListing.garment))
        .filter(GarmentListing.id == cleaned)
        .first()
    )
    if row is None:
        raise AppError(
            f"Listing '{cleaned}' was not found.",
            status_code=404,
            code="listing_not_found",
            details={"listing_id": cleaned},
        )

    return ListingWithGarmentRead.model_validate(row)


def resolve_sample_image_file(
    filename: str,
    images_dir: Path = SAMPLE_IMAGES_DIR,
) -> tuple[Path, str]:
    """Resolve and validate a committed sample image file for HTTP serving."""
    if not _SAFE_FILENAME_RE.match(filename) or ".." in filename:
        raise AppError(
            "Invalid sample image filename.",
            status_code=400,
            code="invalid_image_filename",
        )

    base_dir = images_dir.resolve()
    candidate = (base_dir / filename).resolve()
    if not candidate.is_relative_to(base_dir) or not candidate.is_file():
        raise AppError(
            f"Sample image '{filename}' was not found.",
            status_code=404,
            code="image_not_found",
        )

    media_type = _IMAGE_MIME_TYPES.get(candidate.suffix.lower())
    if media_type is None:
        raise AppError(
            "Unsupported image file type.",
            status_code=400,
            code="unsupported_image_type",
        )

    return candidate, media_type
