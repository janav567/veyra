from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import (
    AvailabilityStatus,
    ChannelType,
    ClosurePosition,
    ClosureType,
    FitType,
    GarmentCategory,
    GarmentCondition,
    ListingRoute,
    NecklineType,
    OpeningType,
    StretchLevel,
)


def _uuid() -> str:
    return str(uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Garment(Base):
    """Canonical garment record shared across retail, resale, rental, and AI modules.

    Nullable booleans/lists distinguish unknown values (None) from confirmed
    negative values (False / []).
    """

    __tablename__ = "garments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[GarmentCategory] = mapped_column(
        SAEnum(GarmentCategory, native_enum=False, length=40),
        nullable=False,
        index=True,
    )
    brand: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # List of image references/URLs (None = unknown, [] = confirmed none)
    images: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    colour: Mapped[str | None] = mapped_column(String(80), nullable=True)
    material: Mapped[str | None] = mapped_column(String(160), nullable=True)
    style: Mapped[str | None] = mapped_column(String(100), nullable=True)
    occasion: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Size labels and actual garment measurements in centimetres keyed by size label
    available_sizes: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    measurements_cm: Mapped[dict[str, dict[str, Any]] | None] = mapped_column(
        JSON, nullable=True
    )

    stretch: Mapped[StretchLevel | None] = mapped_column(
        SAEnum(StretchLevel, native_enum=False, length=20), nullable=True
    )
    fit_type: Mapped[FitType | None] = mapped_column(
        SAEnum(FitType, native_enum=False, length=20), nullable=True
    )
    closure_type: Mapped[ClosureType | None] = mapped_column(
        SAEnum(ClosureType, native_enum=False, length=30), nullable=True
    )
    closure_position: Mapped[ClosurePosition | None] = mapped_column(
        SAEnum(ClosurePosition, native_enum=False, length=30), nullable=True
    )
    opening_type: Mapped[OpeningType | None] = mapped_column(
        SAEnum(OpeningType, native_enum=False, length=30), nullable=True
    )
    neckline_type: Mapped[NecklineType | None] = mapped_column(
        SAEnum(NecklineType, native_enum=False, length=30), nullable=True
    )
    # Per-field confidence scores in [0.0, 1.0] (None = not assessed/unknown)
    field_confidence: Mapped[dict[str, float] | None] = mapped_column(
        JSON, nullable=True
    )
    user_confirmed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    # Accessibility attributes (None = not assessed/unknown, False/[] = confirmed absent)
    accessibility_features: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )
    is_adaptive: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    has_tag_free_finish: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    is_seated_fit_friendly: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    listings: Mapped[list["GarmentListing"]] = relationship(
        "GarmentListing",
        back_populates="garment",
        cascade="all, delete-orphan",
    )


class GarmentListing(Base):
    """Channel-specific purchase or rental listing attached to a Garment."""

    __tablename__ = "garment_listings"
    __table_args__ = (
        CheckConstraint(
            "purchase_price_inr IS NULL OR purchase_price_inr >= 0",
            name="ck_listing_purchase_price_non_negative",
        ),
        CheckConstraint(
            "rental_price_inr IS NULL OR rental_price_inr >= 0",
            name="ck_listing_rental_price_non_negative",
        ),
        CheckConstraint(
            "security_deposit_inr IS NULL OR security_deposit_inr >= 0",
            name="ck_listing_deposit_non_negative",
        ),
        CheckConstraint(
            "rental_duration_days IS NULL OR rental_duration_days >= 1",
            name="ck_listing_rental_duration_positive",
        ),
        CheckConstraint(
            "stock_quantity IS NULL OR stock_quantity >= 0",
            name="ck_listing_stock_non_negative",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    garment_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("garments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    channel: Mapped[ChannelType] = mapped_column(
        SAEnum(ChannelType, native_enum=False, length=20),
        nullable=False,
        index=True,
    )
    # Additive route aligned with user-facing pathways (own/preowned/rental/new)
    route: Mapped[ListingRoute | None] = mapped_column(
        SAEnum(ListingRoute, native_enum=False, length=20),
        nullable=True,
        index=True,
    )
    alterations_allowed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    seller_name: Mapped[str | None] = mapped_column(String(140), nullable=True)
    listing_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    purchase_price_inr: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    rental_price_inr: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    rental_duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    security_deposit_inr: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True
    )

    condition: Mapped[GarmentCondition | None] = mapped_column(
        SAEnum(GarmentCondition, native_enum=False, length=30), nullable=True
    )
    size_label: Mapped[str | None] = mapped_column(String(40), nullable=True)
    availability_status: Mapped[AvailabilityStatus] = mapped_column(
        SAEnum(AvailabilityStatus, native_enum=False, length=20),
        default=AvailabilityStatus.AVAILABLE,
        nullable=False,
    )
    stock_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    garment: Mapped[Garment] = relationship("Garment", back_populates="listings")
