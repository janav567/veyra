"""Routes for querying listings and serving sample garment images (Task N2)."""

from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.features.marketplace.schemas import ListingWithGarmentRead
from app.features.marketplace.service import (
    get_listing_by_id,
    list_listings,
    resolve_sample_image_file,
)
from app.models.enums import GarmentCategory, ListingRoute

router = APIRouter(tags=["listings"])


@router.get("/listings", response_model=list[ListingWithGarmentRead])
def list_listings_endpoint(
    route: ListingRoute | None = Query(default=None),
    category: GarmentCategory | None = Query(default=None),
    max_price_inr: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    db: Session = Depends(get_db),
) -> list[ListingWithGarmentRead]:
    """List available listings with optional route, category, and max price filters."""
    effective_max = max_price_inr if max_price_inr is not None else max_price
    return list_listings(
        db,
        route=route,
        category=category,
        max_price_inr=effective_max,
    )


@router.get("/listings/{listing_id}", response_model=ListingWithGarmentRead)
def get_listing_endpoint(
    listing_id: str,
    db: Session = Depends(get_db),
) -> ListingWithGarmentRead:
    """Fetch a single listing and its garment details by ID."""
    return get_listing_by_id(db, listing_id)


@router.get("/sample-images/{filename}")
def get_sample_image_endpoint(filename: str) -> FileResponse:
    """Serve a committed garment image or placeholder from sample-images/."""
    path, media_type = resolve_sample_image_file(filename)
    return FileResponse(path, media_type=media_type)
