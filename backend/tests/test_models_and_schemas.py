from datetime import datetime, timezone
from decimal import Decimal

from pydantic import ValidationError
import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.database.init_db import (
    CURRENT_SCHEMA_VERSION,
    get_applied_schema_versions,
    init_db,
)
from app.models import Garment, GarmentListing, UserProfile, WardrobeItem
from app.models.enums import (
    AccessibilityFeature,
    BudgetStatus,
    ChannelType,
    ClosurePosition,
    ClosureType,
    CompatibilityLevel,
    DressingStatus,
    FitType,
    GarmentCategory,
    GarmentCondition,
    ImplantedDeviceStatus,
    ListingRoute,
    ModificationDifficulty,
    NecklineType,
    OpeningType,
    RecommendationChannel,
    SizeFitStatus,
    StretchLevel,
    TryOnStatus,
    UncertaintyLevel,
)
from app.schemas import (
    CompatibilityAssessment,
    ESTIMATED_FIT_DISCLAIMER,
    GarmentCreate,
    GarmentListingBase,
    GarmentRecommendationItem,
    GarmentWithListingsRead,
    RecommendationRequest,
    RecommendationResponse,
    ReferenceGarmentAnalysis,
    TailorCardCreateRequest,
    TailorCardRead,
    TryOnRequest,
    TryOnResponse,
    UserProfileCreate,
    WardrobeItemCreate,
)


def _make_session(engine: Engine) -> Session:
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)()


def test_schema_version_recorded_idempotently(test_db_engine: Engine) -> None:
    init_db(test_db_engine)
    db = _make_session(test_db_engine)
    try:
        versions = get_applied_schema_versions(db)
        assert versions == [CURRENT_SCHEMA_VERSION]
    finally:
        db.close()


def test_garment_and_multiple_listings_relationship(test_db_engine: Engine) -> None:
    db = _make_session(test_db_engine)
    try:
        garment = Garment(
            name="Relaxed Front-Open Linen Shirt",
            description="Minimal shirt with concealed magnetic placket.",
            category=GarmentCategory.SHIRT,
            brand=None,
            images=["/placeholders/shirt-1.png"],
            colour="ivory",
            material="linen",
            style="minimal",
            occasion="everyday",
            available_sizes=["M", "L"],
            measurements_cm={"M": {"chest_cm": 106.0, "garment_length_cm": 72.0}},
            stretch=StretchLevel.NONE,
            fit_type=FitType.RELAXED,
            closure_type=ClosureType.MAGNETIC,
            closure_position=ClosurePosition.FRONT,
            accessibility_features=[AccessibilityFeature.MAGNETIC_CLOSURE.value],
            is_adaptive=True,
            has_tag_free_finish=None,  # Unknown
            is_seated_fit_friendly=False,  # Confirmed negative
        )
        garment.listings = [
            GarmentListing(
                channel=ChannelType.RETAIL,
                currency="INR",
                purchase_price_inr=Decimal("2899.00"),
                condition=GarmentCondition.NEW_WITH_TAGS,
                size_label="M",
            ),
            GarmentListing(
                channel=ChannelType.RESALE,
                currency="INR",
                purchase_price_inr=Decimal("1599.00"),
                condition=GarmentCondition.LIKE_NEW,
                size_label="M",
            ),
            GarmentListing(
                channel=ChannelType.RENTAL,
                currency="INR",
                rental_price_inr=Decimal("650.00"),
                rental_duration_days=4,
                security_deposit_inr=Decimal("500.00"),
                condition=GarmentCondition.GENTLY_USED,
                size_label="L",
            ),
        ]
        db.add(garment)
        db.commit()
        db.refresh(garment)

        assert len(garment.listings) == 3
        assert garment.has_tag_free_finish is None
        assert garment.is_seated_fit_friendly is False

        dto = GarmentWithListingsRead.model_validate(garment)
        assert set(dto.available_channels) == {
            ChannelType.RETAIL,
            ChannelType.RESALE,
            ChannelType.RENTAL,
        }

        # Deleting garment cascades listings
        db.delete(garment)
        db.commit()
        assert db.query(GarmentListing).count() == 0
    finally:
        db.close()


def test_profile_and_wardrobe_relationships(test_db_engine: Engine) -> None:
    db = _make_session(test_db_engine)
    try:
        garment = Garment(name="Wool Blazer", category=GarmentCategory.BLAZER)
        profile = UserProfile(
            display_name="Asha",
            measurements_cm={"chest_cm": 96.0},
            budget_min_inr=Decimal("1000.00"),
            budget_max_inr=Decimal("4000.00"),
            requires_dressing_assistance=None,  # Unknown / not disclosed
        )
        db.add_all([garment, profile])
        db.commit()
        db.refresh(garment)
        db.refresh(profile)

        linked_item = WardrobeItem(
            profile_id=profile.id,
            source_garment_id=garment.id,
            name="My Wool Blazer",
            open_to_alteration=True,
            alteration_preferences=["shorten_sleeves"],
        )
        custom_item = WardrobeItem(
            profile_id=profile.id,
            source_garment_id=None,
            name="Owned Cotton Shirt",
            open_to_alteration=False,
        )
        db.add_all([linked_item, custom_item])
        db.commit()

        assert len(profile.wardrobe_items) == 2
        assert linked_item.source_garment_id == garment.id

        # Deleting catalogue garment sets source_garment_id to NULL (keeps wardrobe item)
        db.delete(garment)
        db.commit()
        db.refresh(linked_item)
        assert linked_item.source_garment_id is None

        # Deleting profile cascades wardrobe items
        db.delete(profile)
        db.commit()
        assert db.query(WardrobeItem).count() == 0
    finally:
        db.close()


def test_db_check_constraint_rejects_negative_price(test_db_engine: Engine) -> None:
    db = _make_session(test_db_engine)
    try:
        garment = Garment(name="Test Top", category=GarmentCategory.TOP)
        db.add(garment)
        db.commit()
        bad_listing = GarmentListing(
            garment_id=garment.id,
            channel=ChannelType.RETAIL,
            purchase_price_inr=Decimal("-10.00"),
        )
        db.add(bad_listing)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
    finally:
        db.close()


def test_garment_and_listing_schema_validation() -> None:
    valid = GarmentCreate(
        name="Minimal Shirt",
        category=GarmentCategory.SHIRT,
        measurements_cm={"M": {"chest_cm": 102.0}},
        is_adaptive=None,
        accessibility_features=[],
    )
    assert valid.is_adaptive is None
    assert valid.accessibility_features == []

    # Invalid measurement <= 0
    with pytest.raises(ValidationError):
        GarmentCreate(
            name="Bad Shirt",
            category=GarmentCategory.SHIRT,
            measurements_cm={"M": {"chest_cm": 0}},
        )

    # Empty image reference
    with pytest.raises(ValidationError):
        GarmentCreate(
            name="Bad Image Shirt",
            category=GarmentCategory.SHIRT,
            images=["   "],
        )

    # Rental listing with purchase_price_inr only
    with pytest.raises(ValidationError):
        GarmentListingBase(
            channel=ChannelType.RENTAL,
            purchase_price_inr=Decimal("1000.00"),
        )

    # Retail listing with rental_duration_days
    with pytest.raises(ValidationError):
        GarmentListingBase(
            channel=ChannelType.RETAIL,
            purchase_price_inr=Decimal("1000.00"),
            rental_duration_days=5,
        )


def test_profile_and_wardrobe_schema_validation() -> None:
    # All optional fields omitted / unknown is valid
    minimal_profile = UserProfileCreate()
    assert minimal_profile.measurements_cm is None
    assert minimal_profile.requires_dressing_assistance is None
    assert minimal_profile.currency == "INR"

    # Confirm no medical or disability fields are accepted
    with pytest.raises(ValidationError):
        UserProfileCreate.model_validate({"disability": "none"})

    # Invalid budget range
    with pytest.raises(ValidationError):
        UserProfileCreate(
            budget_min_inr=Decimal("5000.00"),
            budget_max_inr=Decimal("2000.00"),
        )

    # Wardrobe with minimal fields
    wardrobe = WardrobeItemCreate(profile_id="prof-1", name="Everyday Kurta")
    assert wardrobe.open_to_alteration is None


def test_recommendation_contract_validation() -> None:
    # Must include at least one reference source
    with pytest.raises(ValidationError):
        RecommendationRequest(profile_id="prof-1")

    assessment_unknown = CompatibilityAssessment(
        score=None,
        level=CompatibilityLevel.INSUFFICIENT_DATA,
        explanation="Garment measurements unavailable.",
        missing_information=["chest_cm"],
        uncertainty=UncertaintyLevel.HIGH,
    )
    assert assessment_unknown.is_estimate is True
    assert assessment_unknown.score is None

    response = RecommendationResponse(
        request_id="req-1",
        reference_analysis=ReferenceGarmentAnalysis(
            source_garment_id="garm-1",
            missing_information=["stretch"],
            uncertainty=UncertaintyLevel.HIGH,
        ),
        recommendations=[
            GarmentRecommendationItem(
                garment_id="garm-2",
                channel=RecommendationChannel.ADAPTATION,
                title="Button shirt (magnetic conversion candidate)",
                is_closest_yes=True,
                closest_yes_summary="Good fit; fastening alteration suggested.",
                size_compatibility=assessment_unknown,
                accessibility_compatibility=assessment_unknown,
                budget_compatibility=assessment_unknown,
                style_compatibility=assessment_unknown,
                overall_compatibility=assessment_unknown,
                missing_information=["chest_cm"],
                uncertainty=UncertaintyLevel.HIGH,
            )
        ],
        missing_information=["chest_cm"],
        uncertainty=UncertaintyLevel.HIGH,
    )
    assert response.fit_disclaimer == ESTIMATED_FIT_DISCLAIMER


def test_try_on_and_tailor_card_contracts() -> None:
    # Try-on requires explicit consent and adult confirmation
    with pytest.raises(ValidationError):
        TryOnRequest(
            person_image_ref="uploads/a.jpg",
            garment_image_ref="catalogue/b.jpg",
            consent_confirmed=False,
            adult_confirmation=True,
        )
    with pytest.raises(ValidationError):
        TryOnRequest(
            person_image_ref="uploads/a.jpg",
            garment_image_ref="catalogue/b.jpg",
            consent_confirmed=True,
            adult_confirmation=False,
        )

    now = datetime.now(timezone.utc)
    try_on = TryOnResponse(
        job_id="tryon-1",
        status=TryOnStatus.PENDING,
        person_image_ref="uploads/a.jpg",
        garment_image_ref="catalogue/b.jpg",
        created_at=now,
        updated_at=now,
    )
    assert try_on.generated_image_ref is None

    # Tailor card validates cost range and requires professional review
    with pytest.raises(ValidationError):
        TailorCardCreateRequest(
            original_garment={"name": "Shirt"},
            estimated_total_cost_min_inr=Decimal("900.00"),
            estimated_total_cost_max_inr=Decimal("400.00"),
        )

    card = TailorCardRead(
        card_id="card-1",
        original_garment={"name": "Cotton Shirt", "wardrobe_item_id": "w-1"},
        identified_difficulties=["Small front buttons"],
        suggested_modifications=[
            {
                "title": "Hidden magnetic closure",
                "instruction": "Sew concealed magnets behind placket.",
                "difficulty": ModificationDifficulty.MODERATE,
                "relevant_measurements_cm": {"placket_length_cm": 58.0},
            }
        ],
        created_at=now,
    )
    assert card.requires_professional_review is True
    assert card.estimated_total_cost_min_inr is None


def test_j1_additive_fields_and_browser_only_profile_policy() -> None:
    # Browser-only dressing profile fields default safely to unknown/None
    profile = UserProfileCreate()
    assert profile.one_handed_dressing is None
    assert profile.limited_grip is None
    assert profile.limited_overhead_reach is None
    assert profile.implanted_device == ImplantedDeviceStatus.UNKNOWN

    # Valid explicit implanted_device values
    profile_yes = UserProfileCreate(
        one_handed_dressing=True,
        limited_grip=True,
        limited_overhead_reach=False,
        implanted_device=ImplantedDeviceStatus.YES,
    )
    assert profile_yes.implanted_device == "yes"

    # Invalid implanted_device rejected
    with pytest.raises(ValidationError):
        UserProfileCreate.model_validate({"implanted_device": "maybe"})

    # Ensure sensitive J1 dressing fields were NOT added to the SQLite UserProfile model
    db_columns = set(UserProfile.__table__.columns.keys())
    for browser_only_field in (
        "one_handed_dressing",
        "limited_grip",
        "limited_overhead_reach",
        "implanted_device",
    ):
        assert browser_only_field not in db_columns

    # Garment additive fields + field_confidence bounds
    garment = GarmentCreate(
        name="Collared Cotton Shirt",
        category=GarmentCategory.SHIRT,
        opening_type=OpeningType.FULL_FRONT,
        neckline_type=NecklineType.COLLAR,
        field_confidence={"opening_type": 0.92, "neckline_type": 0.85},
        user_confirmed=True,
    )
    assert garment.opening_type == OpeningType.FULL_FRONT
    assert garment.field_confidence["opening_type"] == 0.92
    with pytest.raises(ValidationError):
        GarmentCreate(
            name="Bad Confidence",
            category=GarmentCategory.SHIRT,
            field_confidence={"opening_type": 1.5},
        )

    # Listing additive fields: route, alterations_allowed, is_sample
    listing = GarmentListingBase(
        channel=ChannelType.RENTAL,
        route=ListingRoute.RENTAL,
        rental_price_inr=Decimal("650.00"),
        security_deposit_inr=Decimal("500.00"),
        alterations_allowed=False,
        is_sample=True,
    )
    assert listing.route == ListingRoute.RENTAL
    assert listing.alterations_allowed is False
    assert listing.is_sample is True

    # Evaluation directional statuses + reasons
    unknown_eval = CompatibilityAssessment(
        score=None,
        level=CompatibilityLevel.INSUFFICIENT_DATA,
        explanation="Missing data.",
    )
    rec = GarmentRecommendationItem(
        channel=RecommendationChannel.RESALE,
        title="Sample Shirt",
        size_compatibility=unknown_eval,
        accessibility_compatibility=unknown_eval,
        budget_compatibility=unknown_eval,
        style_compatibility=unknown_eval,
        overall_compatibility=unknown_eval,
        size_status=SizeFitStatus.FITS,
        dressing_status=DressingStatus.BLOCKED,
        budget_status=BudgetStatus.WITHIN,
        reasons=["Magnetic closure blocked because implanted_device is yes."],
    )
    assert rec.size_status == "fits"
    assert rec.dressing_status == "blocked"
    assert rec.budget_status == "within"
    assert len(rec.reasons) == 1

    # Try-on cache_key and saved_result_path
    now = datetime.now(timezone.utc)
    req = TryOnRequest(
        person_image_ref="uploads/p.jpg",
        garment_image_ref="catalogue/g.jpg",
        consent_confirmed=True,
        adult_confirmation=True,
        cache_key="sha256:abc123",
    )
    resp = TryOnResponse(
        job_id="j1",
        status=TryOnStatus.COMPLETED,
        person_image_ref=req.person_image_ref,
        garment_image_ref=req.garment_image_ref,
        cache_key=req.cache_key,
        generated_image_ref="results/j1.png",
        saved_result_path="backend/data/try_on/j1.png",
        created_at=now,
        updated_at=now,
    )
    assert resp.cache_key == "sha256:abc123"
    assert resp.saved_result_path == "backend/data/try_on/j1.png"
