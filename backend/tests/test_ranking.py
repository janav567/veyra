from decimal import Decimal

from fastapi.testclient import TestClient

from app.engines.ranking import compute_style_similarity, rank_listings
from app.features.recommendations.sample_fixtures import get_sample_candidate_listings
from app.models.enums import (
    ChannelType,
    ClosurePosition,
    ClosureType,
    GarmentCategory,
    ImplantedDeviceStatus,
    ListingRoute,
    NecklineType,
    OpeningType,
    StretchLevel,
)
from app.schemas import (
    ALTERATION_PREVIEW_NOTICE,
    BodyMeasurementsCm,
    CandidateListingInput,
    GarmentBase,
    GarmentListingBase,
    GarmentMeasurementsCm,
    ReferenceGarmentAnalysis,
    UserProfileBase,
)


def _profile(**overrides) -> UserProfileBase:
    defaults = {
        "measurements_cm": BodyMeasurementsCm(
            chest_cm=96.0, waist_cm=82.0, shoulder_cm=42.0
        ),
        "budget_max_inr": Decimal("2500.00"),
        "rental_budget_max_inr": Decimal("900.00"),
        "one_handed_dressing": True,
        "limited_grip": True,
        "limited_overhead_reach": True,
        "implanted_device": ImplantedDeviceStatus.UNKNOWN,
    }
    defaults.update(overrides)
    return UserProfileBase(**defaults)


def _reference(**overrides) -> ReferenceGarmentAnalysis:
    defaults = {
        "category": GarmentCategory.SHIRT,
        "colour": "ivory",
        "neckline_type": NecklineType.COLLAR,
    }
    defaults.update(overrides)
    return ReferenceGarmentAnalysis(**defaults)


def test_sample_fixtures_are_marked_sample_and_used_by_default() -> None:
    fixtures = get_sample_candidate_listings()
    assert len(fixtures) >= 6
    assert all(item.listing.is_sample is True for item in fixtures)

    response = rank_listings(profile=_profile(), reference=_reference())
    assert response.using_sample_fixtures is True
    assert response.alteration_preview_notice == ALTERATION_PREVIEW_NOTICE

    rec_ids = {item.id for item in response.recommendations}
    exc_ids = {item.id for item in response.excluded}

    # Eligible options stay in recommendations (including unmeasured unknown)
    assert "sample-velcro-ivory-shirt" in rec_ids
    assert "sample-preowned-button-shirt" in rec_ids
    assert "sample-rental-sage-shirt" in rec_ids
    assert "sample-navy-vneck-knit" in rec_ids
    assert "sample-unmeasured-cream-shirt" in rec_ids

    # Blocked, tight, and over-budget options are excluded with reasons
    assert "sample-magnetic-charcoal-shirt" in exc_ids
    assert "sample-tight-slim-shirt" in exc_ids
    assert "sample-overbudget-ivory-blazer" in exc_ids
    assert "sample-backzip-turtleneck" in exc_ids
    assert all(item.excluded is True and len(item.exclusion_reasons) >= 1 for item in response.excluded)

    # Unknown option is kept AND flagged
    unmeasured = next(
        item for item in response.recommendations if item.id == "sample-unmeasured-cream-shirt"
    )
    assert unmeasured.has_unknowns is True
    assert "size_unknown" in unmeasured.unknown_flags

    # Alteration option carries preview validity notice and non-magnetic suggestion
    button_item = next(
        item for item in response.recommendations if item.id == "sample-preowned-button-shirt"
    )
    assert button_item.alteration_preview_note == ALTERATION_PREVIEW_NOTICE
    assert len(button_item.evaluation.suggested_alterations) == 1
    assert "magnet" not in button_item.evaluation.suggested_alterations[0].title.lower()


def test_style_similarity_scoring_category_colour_neckline() -> None:
    ref = _reference(category=GarmentCategory.SHIRT, colour="ivory", neckline_type=NecklineType.COLLAR)

    exact_score, _ = compute_style_similarity(
        ref,
        GarmentBase(
            name="Exact",
            category=GarmentCategory.SHIRT,
            colour="Ivory",
            neckline_type=NecklineType.COLLAR,
        ),
    )
    family_score, family_reasons = compute_style_similarity(
        ref,
        GarmentBase(
            name="Cream",
            category=GarmentCategory.SHIRT,
            colour="cream",
            neckline_type=NecklineType.COLLAR,
        ),
    )
    diff_colour_score, _ = compute_style_similarity(
        ref,
        GarmentBase(
            name="Sage",
            category=GarmentCategory.SHIRT,
            colour="sage",
            neckline_type=NecklineType.COLLAR,
        ),
    )
    none_score, _ = compute_style_similarity(
        ref,
        GarmentBase(
            name="Top",
            category=GarmentCategory.TOP,
            colour="navy",
            neckline_type=NecklineType.V_NECK,
        ),
    )

    assert exact_score == 1.0
    assert 0.8 <= family_score < 1.0
    assert any("same family" in r.lower() for r in family_reasons)
    assert round(diff_colour_score, 2) == 0.67
    assert none_score == 0.0


def test_ranking_sorts_by_style_similarity_then_total_cost_with_unknown_cost_last() -> None:
    candidates = [
        CandidateListingInput(
            id="exact-expensive",
            garment=GarmentBase(
                name="Exact Expensive",
                category=GarmentCategory.SHIRT,
                colour="ivory",
                neckline_type=NecklineType.COLLAR,
                opening_type=OpeningType.FULL_FRONT,
                closure_type=ClosureType.VELCRO,
                stretch=StretchLevel.NONE,
                measurements_cm={"M": GarmentMeasurementsCm(chest_cm=106.0)},
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RETAIL,
                purchase_price_inr=Decimal("2200.00"),
                size_label="M",
                alterations_allowed=True,
            ),
        ),
        CandidateListingInput(
            id="exact-cheap",
            garment=GarmentBase(
                name="Exact Cheap",
                category=GarmentCategory.SHIRT,
                colour="ivory",
                neckline_type=NecklineType.COLLAR,
                opening_type=OpeningType.FULL_FRONT,
                closure_type=ClosureType.VELCRO,
                stretch=StretchLevel.NONE,
                measurements_cm={"M": GarmentMeasurementsCm(chest_cm=106.0)},
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RESALE,
                purchase_price_inr=Decimal("1200.00"),
                size_label="M",
                alterations_allowed=True,
            ),
        ),
        CandidateListingInput(
            id="exact-unknown-cost",
            garment=GarmentBase(
                name="Exact Unknown Cost",
                category=GarmentCategory.SHIRT,
                colour="ivory",
                neckline_type=NecklineType.COLLAR,
                opening_type=OpeningType.FULL_FRONT,
                closure_type=ClosureType.VELCRO,
                stretch=StretchLevel.NONE,
                measurements_cm={"M": GarmentMeasurementsCm(chest_cm=106.0)},
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RESALE,
                purchase_price_inr=None,
                size_label="M",
                alterations_allowed=True,
            ),
        ),
        CandidateListingInput(
            id="lower-style-cheapest",
            garment=GarmentBase(
                name="Lower Style Cheapest",
                category=GarmentCategory.TOP,
                colour="navy",
                neckline_type=NecklineType.V_NECK,
                opening_type=OpeningType.PULLOVER,
                closure_type=ClosureType.NONE_PULL_ON,
                stretch=StretchLevel.HIGH,
                measurements_cm={"M": GarmentMeasurementsCm(chest_cm=106.0)},
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RESALE,
                purchase_price_inr=Decimal("400.00"),
                size_label="M",
                alterations_allowed=True,
            ),
        ),
    ]

    response = rank_listings(
        profile=_profile(),
        reference=_reference(),
        candidates=candidates,
    )
    assert response.using_sample_fixtures is False
    assert [item.id for item in response.recommendations] == [
        "exact-cheap",
        "exact-expensive",
        "exact-unknown-cost",
        "lower-style-cheapest",
    ]
    assert response.recommendations[2].has_unknowns is True
    assert "budget_unknown" in response.recommendations[2].unknown_flags


def test_multiple_exclusion_reasons_collected() -> None:
    bad_candidate = CandidateListingInput(
        id="tight-and-over",
        garment=GarmentBase(
            name="Tight Expensive Back-Zip Shirt",
            category=GarmentCategory.SHIRT,
            colour="ivory",
            neckline_type=NecklineType.COLLAR,
            opening_type=OpeningType.FULL_BACK,
            closure_type=ClosureType.ZIPPER,
            closure_position=ClosurePosition.BACK,
            stretch=StretchLevel.NONE,
            measurements_cm={"S": GarmentMeasurementsCm(chest_cm=97.0)},
        ),
        listing=GarmentListingBase(
            channel=ChannelType.RETAIL,
            route=ListingRoute.NEW,
            purchase_price_inr=Decimal("5000.00"),
            size_label="S",
            alterations_allowed=False,
        ),
    )

    response = rank_listings(
        profile=_profile(),
        reference=_reference(),
        candidates=[bad_candidate],
    )
    assert response.recommendations == []
    assert len(response.excluded) == 1
    reasons_text = " ".join(response.excluded[0].exclusion_reasons).lower()
    assert "blocked" in reasons_text
    assert "tight" in reasons_text
    assert "over budget" in reasons_text


def test_rank_endpoint_deterministic_and_respects_limit(client: TestClient) -> None:
    payload = {
        "profile": {
            "measurements_cm": {"chest_cm": 96.0, "waist_cm": 82.0, "shoulder_cm": 42.0},
            "budget_max_inr": "2500.00",
            "rental_budget_max_inr": "900.00",
            "one_handed_dressing": True,
            "limited_grip": True,
            "limited_overhead_reach": True,
            "implanted_device": "unknown",
        },
        "reference": {
            "category": "shirt",
            "colour": "ivory",
            "neckline_type": "collar",
        },
        "limit": 3,
    }
    r1 = client.post("/api/recommendations/rank", json=payload)
    r2 = client.post("/api/recommendations/rank", json=payload)
    assert r1.status_code == 200
    assert r1.json() == r2.json()
    data = r1.json()
    assert data["using_sample_fixtures"] is True
    assert len(data["recommendations"]) == 3
    assert len(data["excluded"]) >= 1
    assert data["alteration_preview_notice"] == ALTERATION_PREVIEW_NOTICE
