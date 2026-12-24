"""Feature-local response schema for listings paired with garment data."""

from pydantic import ConfigDict

from app.schemas.garment import GarmentListingRead, GarmentRead


class ListingWithGarmentRead(GarmentListingRead):
    """Single listing record including its parent garment and image references."""

    model_config = ConfigDict(from_attributes=True)

    garment: GarmentRead
