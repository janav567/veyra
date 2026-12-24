from decimal import Decimal
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.database.seed import (
    SAMPLE_IMAGES_DIR,
    get_seed_definitions,
    resolve_sample_image,
    seed_sample_garments,
)
from app.engines.evaluation import evaluate_garment_listing
from app.models import Garment, GarmentListing
from app.models.enums import (
    BudgetStatus,
    ChannelType,
    DressingStatus,
    GarmentCategory,
    ImplantedDeviceStatus,
    ListingRoute,
    SizeFitStatus,
)
from app.schemas import (
    BodyMeasurementsCm,
    GarmentBase,
    GarmentListingBase,
    GarmentWithListingsRead,
    UserProfileBase,
)


def _make_session(engine: Engine) -> Session:
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)()


def test_seed_is_idempotent_and_creates_20_garments_and_listings(
    test_db_engine: Engine,
) -> None:
    db = _make_session(test_db_engine)
    try:
        first = seed_sample_garments(db)
        assert first == {"total": 20, "created": 20, "updated": 0}
        assert db.query(Garment).count() == 20
        assert db.query(GarmentListing).count() == 20

        # Second run must not duplicate rows
        second = seed_sample_garments(db)
        assert second == {"total": 20, "created": 0, "updated": 20}
        assert db.query(Garment).count() == 20
        assert db.query(GarmentListing).count() == 20
    finally:
        db.close()


def test_seed_covers_categories_routes_rentals_and_sample_images(
    test_db_engine: Engine,
) -> None:
    db = _make_session(test_db_engine)
    try:
        seed_sample_garments(db)
        garments = db.query(Garment).all()
        listings = db.query(GarmentListing).all()

        categories = {g.category for g in garments}
        assert categories == {
            GarmentCategory.SHIRT,
            GarmentCategory.ETHNIC_WEAR,
            GarmentCategory.JACKET,
        }

        routes = {l.route for l in listings}
        assert routes == {
            ListingRoute.OWN,
            ListingRoute.PREOWNED,
            ListingRoute.RENTAL,
            ListingRoute.NEW,
        }

        # Every listing is marked sample and passes GarmentWithListingsRead DTO validation
        for g in garments:
            dto = GarmentWithListingsRead.model_validate(g)
            assert len(dto.listings) == 1
            assert dto.images
            for rel_path in dto.images:
                assert rel_path.startswith("sample-images/")
                full_path = SAMPLE_IMAGES_DIR.parent / rel_path
                assert full_path.is_file(), f"Missing image file: {full_path}"

        for lst in listings:
            assert lst.is_sample is True
            assert lst.currency == "INR"
            if lst.channel == ChannelType.RENTAL or lst.route == ListingRoute.RENTAL:
                assert lst.alterations_allowed is False
                assert lst.rental_price_inr is not None
                assert lst.security_deposit_inr is not None
                assert lst.rental_duration_days is not None
                assert lst.purchase_price_inr is None
            else:
                assert lst.purchase_price_inr is not None
                assert lst.security_deposit_inr is None
    finally:
        db.close()


def test_seed_produces_pass_and_fail_mix_under_j2_evaluation(
    test_db_engine: Engine,
) -> None:
    db = _make_session(test_db_engine)
    try:
        seed_sample_garments(db)
        garments = db.query(Garment).all()

        profile = UserProfileBase(
            measurements_cm=BodyMeasurementsCm(
                chest_cm=96.0, waist_cm=82.0, shoulder_cm=42.0
            ),
            budget_max_inr=Decimal("2500.00"),
            rental_budget_max_inr=Decimal("900.00"),
            one_handed_dressing=True,
            limited_grip=True,
            limited_overhead_reach=True,
            implanted_device=ImplantedDeviceStatus.UNKNOWN,
        )

        size_statuses: set[SizeFitStatus] = set()
        dressing_statuses: set[DressingStatus] = set()
        budget_statuses: set[BudgetStatus] = set()

        for g in garments:
            g_dto = GarmentBase.model_validate(
                {
                    "name": g.name,
                    "description": g.description,
                    "category": g.category,
                    "colour": g.colour,
                    "material": g.material,
                    "style": g.style,
                    "occasion": g.occasion,
                    "available_sizes": g.available_sizes,
                    "measurements_cm": g.measurements_cm,
                    "stretch": g.stretch,
                    "fit_type": g.fit_type,
                    "closure_type": g.closure_type,
                    "closure_position": g.closure_position,
                    "opening_type": g.opening_type,
                    "neckline_type": g.neckline_type,
                    "user_confirmed": g.user_confirmed,
                }
            )
            lst = g.listings[0]
            l_dto = GarmentListingBase(
                channel=lst.channel,
                route=lst.route,
                alterations_allowed=lst.alterations_allowed,
                is_sample=lst.is_sample,
                seller_name=lst.seller_name,
                purchase_price_inr=lst.purchase_price_inr,
                rental_price_inr=lst.rental_price_inr,
                rental_duration_days=lst.rental_duration_days,
                security_deposit_inr=lst.security_deposit_inr,
                condition=lst.condition,
                size_label=lst.size_label,
            )
            res = evaluate_garment_listing(profile, g_dto, l_dto)
            size_statuses.add(res.size_status)
            dressing_statuses.add(res.dressing_status)
            budget_statuses.add(res.budget_status)

        assert {
            SizeFitStatus.FITS,
            SizeFitStatus.TIGHT,
            SizeFitStatus.LOOSE,
            SizeFitStatus.UNKNOWN,
        }.issubset(size_statuses)
        assert {
            DressingStatus.EASY,
            DressingStatus.NEEDS_CHANGE,
            DressingStatus.BLOCKED,
        }.issubset(dressing_statuses)
        assert {
            BudgetStatus.WITHIN,
            BudgetStatus.OVER,
        }.issubset(budget_statuses)
    finally:
        db.close()


def test_resolve_sample_image_prefers_real_photo_over_placeholder(
    tmp_path: Path,
) -> None:
    (tmp_path / "shirt-placeholder.svg").write_text("<svg/>", encoding="utf-8")
    assert resolve_sample_image("seed-garment-01", "shirt", images_dir=tmp_path) == [
        "sample-images/shirt-placeholder.svg"
    ]

    (tmp_path / "shirt.jpg").write_bytes(b"fake-jpg")
    assert resolve_sample_image("seed-garment-01", "shirt", images_dir=tmp_path) == [
        "sample-images/shirt.jpg"
    ]

    (tmp_path / "seed-garment-01.png").write_bytes(b"fake-png")
    assert resolve_sample_image("seed-garment-01", "shirt", images_dir=tmp_path) == [
        "sample-images/seed-garment-01.png"
    ]

    assert len(get_seed_definitions()) == 20
