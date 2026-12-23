from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    JSON,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import FitType


def _uuid() -> str:
    return str(uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserProfile(Base):
    """User fit, style, budget (INR), and dressing accessibility preferences.

    All preference fields are optional so users never have to share unknown
    measurements or disclose medical conditions or disabilities.
    """

    __tablename__ = "user_profiles"
    __table_args__ = (
        CheckConstraint(
            "budget_min_inr IS NULL OR budget_min_inr >= 0",
            name="ck_profile_budget_min_non_negative",
        ),
        CheckConstraint(
            "budget_max_inr IS NULL OR budget_max_inr >= 0",
            name="ck_profile_budget_max_non_negative",
        ),
        CheckConstraint(
            "rental_budget_max_inr IS NULL OR rental_budget_max_inr >= 0",
            name="ck_profile_rental_budget_non_negative",
        ),
        CheckConstraint(
            "budget_min_inr IS NULL OR budget_max_inr IS NULL OR budget_min_inr <= budget_max_inr",
            name="ck_profile_budget_range_valid",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    display_name: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # Body measurements in centimetres (all individual keys optional)
    measurements_cm: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    preferred_fit: Mapped[FitType | None] = mapped_column(
        SAEnum(FitType, native_enum=False, length=20), nullable=True
    )
    preferred_styles: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    preferred_colours: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    budget_min_inr: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    budget_max_inr: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    rental_budget_max_inr: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    preferred_channels: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    # Practical dressing preferences (no disability or medical fields)
    preferred_closures: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    avoided_closures: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    accessibility_preferences: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )
    requires_dressing_assistance: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    dressing_assistance_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    wardrobe_items: Mapped[list["WardrobeItem"]] = relationship(
        "WardrobeItem",
        back_populates="profile",
        cascade="all, delete-orphan",
    )
