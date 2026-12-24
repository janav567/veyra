"""Idempotent seed script for 20 sample upper-body garments and listings (Task N1).

Populates 20 garments (shirts, kurtas, jackets) across `own`, `preowned`,
`rental`, and `new` routes with measurements, construction attributes, INR
prices, rental deposits, `alterations_allowed` (False for rentals), and
`is_sample=True`.

Usage:
    cd backend && ./venv/bin/python -m app.database.seed
"""

from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.database.init_db import init_db
from app.database.session import Base, SessionLocal, engine
from app.models.enums import (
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
from app.models.garment import Garment, GarmentListing
from app.schemas.garment import GarmentBase, GarmentListingBase
from app.utils.paths import PROJECT_ROOT

SAMPLE_IMAGES_DIR = PROJECT_ROOT / "sample-images"
_RASTER_EXTS = (".jpg", ".jpeg", ".png", ".webp")


def resolve_sample_image(
    garment_id: str,
    kind: str,
    images_dir: Path = SAMPLE_IMAGES_DIR,
) -> list[str]:
    """Resolve a real photo from sample-images/ if present, else its placeholder."""
    for ext in (*_RASTER_EXTS, ".svg"):
        specific = images_dir / f"{garment_id}{ext}"
        if specific.is_file():
            return [f"sample-images/{specific.name}"]

    for ext in _RASTER_EXTS:
        category_photo = images_dir / f"{kind}{ext}"
        if category_photo.is_file():
            return [f"sample-images/{category_photo.name}"]

    placeholder = images_dir / f"{kind}-placeholder.svg"
    if placeholder.is_file():
        return [f"sample-images/{placeholder.name}"]

    raise FileNotFoundError(
        f"Missing placeholder image for kind='{kind}' in {images_dir}"
    )


def _entry(
    *,
    idx: int,
    kind: str,
    name: str,
    description: str,
    category: GarmentCategory,
    colour: str,
    material: str,
    style: str,
    occasion: str,
    size_label: str,
    measurements: dict[str, float] | None,
    stretch: StretchLevel | None,
    fit_type: FitType,
    closure_type: ClosureType | None,
    closure_position: ClosurePosition | None,
    opening_type: OpeningType | None,
    neckline_type: NecklineType | None,
    route: ListingRoute,
    alterations_allowed: bool | None,
    purchase_price_inr: str | None = None,
    rental_price_inr: str | None = None,
    rental_duration_days: int | None = None,
    security_deposit_inr: str | None = None,
    condition: GarmentCondition = GarmentCondition.LIKE_NEW,
    seller_name: str = "VEYRA Sample Catalogue",
) -> dict[str, Any]:
    garment_id = f"seed-garment-{idx:02d}"
    listing_id = f"seed-listing-{idx:02d}"

    if route == ListingRoute.RENTAL:
        channel = ChannelType.RENTAL
        alterations_allowed = False
    elif route in (ListingRoute.PREOWNED, ListingRoute.OWN):
        channel = ChannelType.RESALE
    else:
        channel = ChannelType.RETAIL

    return {
        "garment_id": garment_id,
        "listing_id": listing_id,
        "kind": kind,
        "garment": {
            "name": name,
            "description": description,
            "category": category,
            "colour": colour,
            "material": material,
            "style": style,
            "occasion": occasion,
            "available_sizes": [size_label],
            "measurements_cm": (
                {size_label: measurements} if measurements is not None else None
            ),
            "stretch": stretch,
            "fit_type": fit_type,
            "closure_type": closure_type,
            "closure_position": closure_position,
            "opening_type": opening_type,
            "neckline_type": neckline_type,
            "user_confirmed": True,
        },
        "listing": {
            "channel": channel,
            "route": route,
            "alterations_allowed": alterations_allowed,
            "is_sample": True,
            "seller_name": seller_name,
            "currency": "INR",
            "purchase_price_inr": (
                Decimal(purchase_price_inr) if purchase_price_inr is not None else None
            ),
            "rental_price_inr": (
                Decimal(rental_price_inr) if rental_price_inr is not None else None
            ),
            "rental_duration_days": rental_duration_days,
            "security_deposit_inr": (
                Decimal(security_deposit_inr)
                if security_deposit_inr is not None
                else None
            ),
            "condition": condition,
            "size_label": size_label,
        },
    }


def get_seed_definitions(images_dir: Path = SAMPLE_IMAGES_DIR) -> list[dict[str, Any]]:
    """Return 20 validated upper-body garment + listing seed definitions."""
    raw_items = [
        # --- SHIRTS (1-7) ---
        _entry(
            idx=1,
            kind="shirt",
            name="Adaptive Velcro Ivory Linen Shirt",
            description="Full-front linen shirt with concealed Velcro tabs. Passes fit, dressing, and budget.",
            category=GarmentCategory.SHIRT,
            colour="ivory",
            material="100% linen",
            style="minimal",
            occasion="everyday",
            size_label="M",
            measurements={"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 44.0, "garment_length_cm": 72.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.RELAXED,
            closure_type=ClosureType.VELCRO,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.NEW,
            alterations_allowed=True,
            purchase_price_inr="1899.00",
            condition=GarmentCondition.NEW_WITH_TAGS,
        ),
        _entry(
            idx=2,
            kind="shirt",
            name="Pre-owned Button-Front Cotton Shirt",
            description="Classic cotton shirt; buttons need adaptation for limited grip or one-handed dressing.",
            category=GarmentCategory.SHIRT,
            colour="ivory",
            material="100% cotton",
            style="minimal",
            occasion="work",
            size_label="M",
            measurements={"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 44.0, "garment_length_cm": 71.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.REGULAR,
            closure_type=ClosureType.BUTTONS,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.PREOWNED,
            alterations_allowed=True,
            purchase_price_inr="1299.00",
        ),
        _entry(
            idx=3,
            kind="shirt",
            name="Sage Linen Front-Open Rental Shirt",
            description="Rental shirt with easy Velcro front placket and refundable deposit.",
            category=GarmentCategory.SHIRT,
            colour="sage",
            material="linen cotton",
            style="editorial",
            occasion="smart_casual",
            size_label="M",
            measurements={"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 44.0},
            stretch=StretchLevel.LOW,
            fit_type=FitType.RELAXED,
            closure_type=ClosureType.VELCRO,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.RENTAL,
            alterations_allowed=False,
            rental_price_inr="650.00",
            rental_duration_days=4,
            security_deposit_inr="500.00",
        ),
        _entry(
            idx=4,
            kind="shirt",
            name="Owned Chambray Button Shirt",
            description="Owned wardrobe shirt; candidate for placket snap/Velcro conversion.",
            category=GarmentCategory.SHIRT,
            colour="blue",
            material="cotton chambray",
            style="casual",
            occasion="everyday",
            size_label="M",
            measurements={"chest_cm": 104.0, "waist_cm": 90.0, "shoulder_cm": 43.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.REGULAR,
            closure_type=ClosureType.BUTTONS,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.OWN,
            alterations_allowed=True,
            purchase_price_inr="0.00",
            condition=GarmentCondition.GENTLY_USED,
        ),
        _entry(
            idx=5,
            kind="shirt",
            name="Slim Poplin Tailored Shirt (Tight Fit)",
            description="Narrow cut shirt that fails chest/waist/shoulder ease for a 96 cm chest.",
            category=GarmentCategory.SHIRT,
            colour="ivory",
            material="cotton poplin",
            style="tailored",
            occasion="work",
            size_label="S",
            measurements={"chest_cm": 97.0, "waist_cm": 83.0, "shoulder_cm": 40.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.SLIM,
            closure_type=ClosureType.VELCRO,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.PREOWNED,
            alterations_allowed=False,
            purchase_price_inr="1100.00",
        ),
        _entry(
            idx=6,
            kind="shirt",
            name="Charcoal Magnetic Adaptive Shirt",
            description="Magnetic closure shirt — easy when implanted_device=no, blocked when yes/unknown.",
            category=GarmentCategory.SHIRT,
            colour="charcoal",
            material="cotton twill",
            style="minimal",
            occasion="work",
            size_label="M",
            measurements={"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 44.0},
            stretch=StretchLevel.LOW,
            fit_type=FitType.RELAXED,
            closure_type=ClosureType.MAGNETIC,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.NEW,
            alterations_allowed=True,
            purchase_price_inr="2199.00",
            condition=GarmentCondition.NEW_WITH_TAGS,
        ),
        _entry(
            idx=7,
            kind="shirt",
            name="Cream Unmeasured Linen Shirt",
            description="Missing garment measurements to test unknown size handling.",
            category=GarmentCategory.SHIRT,
            colour="cream",
            material="linen",
            style="minimal",
            occasion="everyday",
            size_label="M",
            measurements=None,
            stretch=StretchLevel.NONE,
            fit_type=FitType.RELAXED,
            closure_type=ClosureType.VELCRO,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.NEW,
            alterations_allowed=None,
            purchase_price_inr="1599.00",
            condition=GarmentCondition.NEW_WITH_TAGS,
        ),
        # --- KURTAS / ETHNIC WEAR (8-14) ---
        _entry(
            idx=8,
            kind="kurta",
            name="Forest Green Front-Open Velcro Kurta",
            description="Full-front adaptive cotton kurta with easy Velcro placket.",
            category=GarmentCategory.ETHNIC_WEAR,
            colour="forest green",
            material="handloom cotton",
            style="minimal",
            occasion="everyday",
            size_label="M",
            measurements={"chest_cm": 108.0, "waist_cm": 94.0, "shoulder_cm": 44.0, "garment_length_cm": 98.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.RELAXED,
            closure_type=ClosureType.VELCRO,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.V_NECK,
            route=ListingRoute.NEW,
            alterations_allowed=True,
            purchase_price_inr="2150.00",
            condition=GarmentCondition.NEW_WITH_TAGS,
        ),
        _entry(
            idx=9,
            kind="kurta",
            name="Owned Indigo Wrap Kurta",
            description="Owned tie-wrap kurta; tie straps can be converted to Velcro tabs.",
            category=GarmentCategory.ETHNIC_WEAR,
            colour="navy",
            material="cotton slub",
            style="editorial",
            occasion="everyday",
            size_label="M",
            measurements={"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 43.5},
            stretch=StretchLevel.NONE,
            fit_type=FitType.ADJUSTABLE,
            closure_type=ClosureType.TIE_WRAP,
            closure_position=ClosurePosition.SIDE,
            opening_type=OpeningType.WRAP,
            neckline_type=NecklineType.WRAP,
            route=ListingRoute.OWN,
            alterations_allowed=True,
            purchase_price_inr="0.00",
            condition=GarmentCondition.GOOD,
        ),
        _entry(
            idx=10,
            kind="kurta",
            name="Blush Hook-Placket Cotton Kurta",
            description="Pre-owned partial-front kurta with small hooks; needs adaptation for grip/overhead.",
            category=GarmentCategory.ETHNIC_WEAR,
            colour="blush",
            material="mulmul cotton",
            style="classic",
            occasion="festive",
            size_label="M",
            measurements={"chest_cm": 104.0, "waist_cm": 90.0, "shoulder_cm": 43.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.REGULAR,
            closure_type=ClosureType.HOOKS,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.PARTIAL_FRONT,
            neckline_type=NecklineType.CREW,
            route=ListingRoute.PREOWNED,
            alterations_allowed=True,
            purchase_price_inr="1150.00",
        ),
        _entry(
            idx=11,
            kind="kurta",
            name="Ivory Back-Zip Festive Kurta (Blocked)",
            description="Back-zipper kurta that blocks one-handed and limited-overhead dressing.",
            category=GarmentCategory.ETHNIC_WEAR,
            colour="ivory",
            material="chanderi silk blend",
            style="festive",
            occasion="festive",
            size_label="M",
            measurements={"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 44.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.TAILORED,
            closure_type=ClosureType.ZIPPER,
            closure_position=ClosurePosition.BACK,
            opening_type=OpeningType.FULL_BACK,
            neckline_type=NecklineType.BOAT,
            route=ListingRoute.RENTAL,
            alterations_allowed=False,
            rental_price_inr="800.00",
            rental_duration_days=3,
            security_deposit_inr="1000.00",
        ),
        _entry(
            idx=12,
            kind="kurta",
            name="Designer Raw Silk Kurta (Over Budget)",
            description="Easy front-open kurta priced above typical INR 2,500 budget.",
            category=GarmentCategory.ETHNIC_WEAR,
            colour="beige",
            material="raw silk",
            style="editorial",
            occasion="occasion",
            size_label="M",
            measurements={"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 44.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.RELAXED,
            closure_type=ClosureType.VELCRO,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.NEW,
            alterations_allowed=False,
            purchase_price_inr="5400.00",
            condition=GarmentCondition.NEW_WITH_TAGS,
        ),
        _entry(
            idx=13,
            kind="kurta",
            name="Stretchy Scoop-Neck Everyday Kurta",
            description="High-stretch knit kurta with wide scoop neck; easy overhead entry.",
            category=GarmentCategory.ETHNIC_WEAR,
            colour="sage",
            material="cotton jersey",
            style="minimal",
            occasion="everyday",
            size_label="M",
            measurements={"chest_cm": 104.0, "waist_cm": 90.0, "shoulder_cm": 43.0},
            stretch=StretchLevel.HIGH,
            fit_type=FitType.REGULAR,
            closure_type=ClosureType.NONE_PULL_ON,
            closure_position=ClosurePosition.NONE,
            opening_type=OpeningType.PULLOVER,
            neckline_type=NecklineType.SCOOP,
            route=ListingRoute.PREOWNED,
            alterations_allowed=True,
            purchase_price_inr="899.00",
        ),
        _entry(
            idx=14,
            kind="kurta",
            name="Mustard Festive Rental Kurta",
            description="Rental front-open kurta within rental budget; alterations disallowed.",
            category=GarmentCategory.ETHNIC_WEAR,
            colour="beige",
            material="silk cotton",
            style="festive",
            occasion="festive",
            size_label="M",
            measurements={"chest_cm": 108.0, "waist_cm": 94.0, "shoulder_cm": 44.0},
            stretch=StretchLevel.LOW,
            fit_type=FitType.RELAXED,
            closure_type=ClosureType.SNAPS,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.V_NECK,
            route=ListingRoute.RENTAL,
            alterations_allowed=False,
            rental_price_inr="750.00",
            rental_duration_days=4,
            security_deposit_inr="600.00",
        ),
        # --- JACKETS (15-20) ---
        _entry(
            idx=15,
            kind="jacket",
            name="Owned Zip-Front Cotton Twill Jacket",
            description="Owned jacket with separating front zipper; grip pull tab makes dressing easier.",
            category=GarmentCategory.JACKET,
            colour="olive",
            material="cotton twill",
            style="casual",
            occasion="everyday",
            size_label="M",
            measurements={"chest_cm": 110.0, "waist_cm": 96.0, "shoulder_cm": 44.5, "garment_length_cm": 64.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.RELAXED,
            closure_type=ClosureType.ZIPPER,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.OWN,
            alterations_allowed=True,
            purchase_price_inr="0.00",
            condition=GarmentCondition.GOOD,
        ),
        _entry(
            idx=16,
            kind="jacket",
            name="Adaptive Velcro Khadi Utility Jacket",
            description="Full-front Velcro jacket with generous armhole; passes fit, dressing, and budget.",
            category=GarmentCategory.JACKET,
            colour="beige",
            material="handspun khadi",
            style="minimal",
            occasion="everyday",
            size_label="M",
            measurements={"chest_cm": 110.0, "waist_cm": 96.0, "shoulder_cm": 44.5},
            stretch=StretchLevel.NONE,
            fit_type=FitType.RELAXED,
            closure_type=ClosureType.VELCRO,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.PREOWNED,
            alterations_allowed=True,
            purchase_price_inr="1750.00",
        ),
        _entry(
            idx=17,
            kind="jacket",
            name="Oversized Linen Chore Jacket (Loose Fit)",
            description="Very roomy XL chore jacket exceeding 16 cm chest ease for a 96 cm body.",
            category=GarmentCategory.JACKET,
            colour="navy",
            material="heavy linen",
            style="editorial",
            occasion="everyday",
            size_label="XL",
            measurements={"chest_cm": 122.0, "waist_cm": 110.0, "shoulder_cm": 48.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.OVERSIZED,
            closure_type=ClosureType.VELCRO,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.OWN,
            alterations_allowed=True,
            purchase_price_inr="0.00",
            condition=GarmentCondition.LIKE_NEW,
        ),
        _entry(
            idx=18,
            kind="jacket",
            name="Luxury Wool Blend Rental Jacket (Over Budget)",
            description="Rental jacket with high rental fee + deposit exceeding INR 900 rental budget.",
            category=GarmentCategory.JACKET,
            colour="charcoal",
            material="wool blend",
            style="tailored",
            occasion="formal",
            size_label="M",
            measurements={"chest_cm": 108.0, "waist_cm": 94.0, "shoulder_cm": 44.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.TAILORED,
            closure_type=ClosureType.BUTTONS,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.V_NECK,
            route=ListingRoute.RENTAL,
            alterations_allowed=False,
            rental_price_inr="1400.00",
            rental_duration_days=4,
            security_deposit_inr="2000.00",
        ),
        _entry(
            idx=19,
            kind="jacket",
            name="Denim Snap-Front Rental Jacket",
            description="Affordable rental jacket with front snaps and refundable deposit.",
            category=GarmentCategory.JACKET,
            colour="blue",
            material="100% cotton denim",
            style="casual",
            occasion="everyday",
            size_label="M",
            measurements={"chest_cm": 108.0, "waist_cm": 94.0, "shoulder_cm": 44.0},
            stretch=StretchLevel.LOW,
            fit_type=FitType.REGULAR,
            closure_type=ClosureType.SNAPS,
            closure_position=ClosurePosition.FRONT,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            route=ListingRoute.RENTAL,
            alterations_allowed=False,
            rental_price_inr="700.00",
            rental_duration_days=5,
            security_deposit_inr="800.00",
        ),
        _entry(
            idx=20,
            kind="jacket",
            name="Owned Rigid Turtleneck Pullover Windbreaker",
            description="Non-stretch pullover turtleneck jacket blocked for limited overhead reach.",
            category=GarmentCategory.JACKET,
            colour="black",
            material="nylon shell",
            style="sport",
            occasion="outdoor",
            size_label="M",
            measurements={"chest_cm": 108.0, "waist_cm": 94.0, "shoulder_cm": 44.0},
            stretch=StretchLevel.NONE,
            fit_type=FitType.REGULAR,
            closure_type=ClosureType.NONE_PULL_ON,
            closure_position=ClosurePosition.NONE,
            opening_type=OpeningType.PULLOVER,
            neckline_type=NecklineType.TURTLENECK,
            route=ListingRoute.OWN,
            alterations_allowed=True,
            purchase_price_inr="0.00",
            condition=GarmentCondition.FAIR,
        ),
    ]

    for item in raw_items:
        item["garment"]["images"] = resolve_sample_image(
            item["garment_id"], item["kind"], images_dir=images_dir
        )
        # Validate strictly against shared T4/J1 Pydantic schemas.
        GarmentBase.model_validate(item["garment"])
        GarmentListingBase.model_validate(item["listing"])

    return raw_items


def seed_sample_garments(
    db: Session,
    images_dir: Path = SAMPLE_IMAGES_DIR,
) -> dict[str, int]:
    """Idempotently upsert 20 sample garments and their listings."""
    definitions = get_seed_definitions(images_dir=images_dir)
    created = 0
    updated = 0

    for item in definitions:
        g_id = item["garment_id"]
        l_id = item["listing_id"]
        g_data = item["garment"]
        l_data = item["listing"]

        garment = db.get(Garment, g_id)
        if garment is None:
            garment = Garment(id=g_id, **g_data)
            db.add(garment)
            created += 1
        else:
            for key, value in g_data.items():
                setattr(garment, key, value)
            updated += 1

        listing = db.get(GarmentListing, l_id)
        if listing is None:
            listing = GarmentListing(id=l_id, garment_id=g_id, **l_data)
            db.add(listing)
        else:
            listing.garment_id = g_id
            for key, value in l_data.items():
                setattr(listing, key, value)

    db.commit()
    return {"total": len(definitions), "created": created, "updated": updated}


def _ensure_compatible_local_schema() -> None:
    """Recreate local dev SQLite tables if created before J1 additive columns."""
    inspector = inspect(engine)
    if inspector.has_table("garments"):
        cols = {col["name"] for col in inspector.get_columns("garments")}
        if "opening_type" not in cols:
            Base.metadata.drop_all(bind=engine)
    init_db(engine)


def main() -> None:
    _ensure_compatible_local_schema()
    db = SessionLocal()
    try:
        summary = seed_sample_garments(db)
        print(
            f"Seeded {summary['total']} sample garments "
            f"(created={summary['created']}, updated={summary['updated']})."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
