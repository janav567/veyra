from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import (
    ClosurePosition,
    ClosureType,
    FitType,
    GarmentCategory,
    GarmentCondition,
    StretchLevel,
)


def _uuid() -> str:
    return str(uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class WardrobeItem(Base):
    """Garment already owned by a user, including optional alteration preferences."""

    __tablename__ = "wardrobe_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    profile_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_garment_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("garments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[GarmentCategory | None] = mapped_column(
        SAEnum(GarmentCategory, native_enum=False, length=40), nullable=True
    )
    brand: Mapped[str | None] = mapped_column(String(120), nullable=True)
    images: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    colour: Mapped[str | None] = mapped_column(String(80), nullable=True)
    material: Mapped[str | None] = mapped_column(String(160), nullable=True)
    style: Mapped[str | None] = mapped_column(String(100), nullable=True)
    occasion: Mapped[str | None] = mapped_column(String(100), nullable=True)
    size_label: Mapped[str | None] = mapped_column(String(40), nullable=True)

    measurements_cm: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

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
    accessibility_features: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )

    condition: Mapped[GarmentCondition | None] = mapped_column(
        SAEnum(GarmentCondition, native_enum=False, length=30), nullable=True
    )
    open_to_alteration: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    alteration_preferences: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )
    alteration_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    profile: Mapped["UserProfile"] = relationship(
        "UserProfile", back_populates="wardrobe_items"
    )
    source_garment: Mapped["Garment | None"] = relationship("Garment")
