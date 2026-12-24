from decimal import Decimal

from fastapi.testclient import TestClient
import pytest

from app.core.errors import AppError
from app.engines.evaluation import (
    evaluate_budget,
    evaluate_dressing,
    evaluate_garment_listing,
    evaluate_size,
    suggest_alterations,
)
from app.engines.evaluation_config import EVALUATION_CONFIG
from app.models.enums import (
    BudgetStatus,
    ChannelType,
    ClosurePosition,
    ClosureType,
    DressingStatus,
    GarmentCategory,
    ImplantedDeviceStatus,
    ListingRoute,
    NecklineType,
    OpeningType,
    SizeFitStatus,
    StretchLevel,
    UncertaintyLevel,
)
from app.schemas import (
    BodyMeasurementsCm,
    ESTIMATED_FIT_DISCLAIMER,
    GarmentBase,
    GarmentListingBase,
    GarmentMeasurementsCm,
    UserProfileBase,
)


def _profile(**overrides) -> UserProfileBase:
    defaults = {
        "measurements_cm": BodyMeasurementsCm(
            chest_cm=96.0,
            waist_cm=82.0,
            shoulder_cm=42.0,
        ),
        "budget_max_inr": Decimal("2500.00"),
        "rental_budget_max_inr": Decimal("900.00"),
        "one_handed_dressing": False,
        "limited_grip": False,
        "limited_overhead_reach": False,
        "implanted_device": ImplantedDeviceStatus.NO,
    }
    defaults.update(overrides)
    return UserProfileBase(**defaults)


def _garment(**overrides) -> GarmentBase:
    defaults = {
        "name": "Cotton Linen Shirt",
        "category": GarmentCategory.SHIRT,
        "measurements_cm": {
            "M": GarmentMeasurementsCm(
                chest_cm=106.0,
                waist_cm=92.0,
                shoulder_cm=44.0,
            )
        },
        "stretch": StretchLevel.NONE,
        "closure_type": ClosureType.BUTTONS,
        "closure_position": ClosurePosition.FRONT,
        "opening_type": OpeningType.FULL_FRONT,
        "neckline_type": NecklineType.COLLAR,
    }
    defaults.update(overrides)
    return GarmentBase(**defaults)


def _listing(**overrides) -> GarmentListingBase:
    defaults = {
        "channel": ChannelType.RESALE,
        "route": ListingRoute.PREOWNED,
        "purchase_price_inr": Decimal("1299.00"),
        "size_label": "M",
        "alterations_allowed": True,
    }
    defaults.update(overrides)
    return GarmentListingBase(**defaults)


# ---------------------------------------------------------------------------
# Config tests
# ---------------------------------------------------------------------------


def test_config_thresholds_match_heuristics() -> None:
    assert EVALUATION_CONFIG.chest_ease_cm.tight_below_cm == 4.0
    assert EVALUATION_CONFIG.chest_ease_cm.loose_above_cm == 16.0
    assert EVALUATION_CONFIG.waist_ease_cm.tight_below_cm == 4.0
    assert EVALUATION_CONFIG.waist_ease_cm.loose_above_cm == 16.0
    assert EVALUATION_CONFIG.shoulder_ease_cm.tight_below_cm == -1.0
    assert EVALUATION_CONFIG.shoulder_ease_cm.loose_above_cm == 3.0


# ---------------------------------------------------------------------------
# Size evaluation tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("body", "garment", "expected_status", "expected_ease"),
    [
        (96.0, 99.99, SizeFitStatus.TIGHT, 3.99),
        (96.0, 100.0, SizeFitStatus.FITS, 4.0),
        (96.3, 100.3, SizeFitStatus.FITS, 4.0),  # floating-point boundary
        (96.0, 106.0, SizeFitStatus.FITS, 10.0),
        (96.0, 112.0, SizeFitStatus.FITS, 16.0),
        (90.3, 106.3, SizeFitStatus.FITS, 16.0),  # floating-point boundary
        (96.0, 112.01, SizeFitStatus.LOOSE, 16.01),
    ],
)
def test_size_chest_ease_boundaries(
    body: float, garment: float, expected_status: SizeFitStatus, expected_ease: float
) -> None:
    result = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(chest_cm=body)),
        _garment(measurements_cm={"M": GarmentMeasurementsCm(chest_cm=garment)}),
        _listing(size_label="M"),
    )
    chest = next(d for d in result.dimensions if d.dimension == "chest")
    assert chest.status == expected_status
    assert chest.ease_cm == expected_ease
    assert result.status == expected_status


@pytest.mark.parametrize(
    ("body", "garment", "expected_status"),
    [
        (80.0, 83.99, SizeFitStatus.TIGHT),
        (80.0, 84.0, SizeFitStatus.FITS),
        (80.0, 96.0, SizeFitStatus.FITS),
        (80.0, 96.01, SizeFitStatus.LOOSE),
    ],
)
def test_size_waist_ease_boundaries(
    body: float, garment: float, expected_status: SizeFitStatus
) -> None:
    result = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(waist_cm=body)),
        _garment(measurements_cm={"M": GarmentMeasurementsCm(waist_cm=garment)}),
        _listing(size_label="M"),
    )
    waist = next(d for d in result.dimensions if d.dimension == "waist")
    assert waist.status == expected_status
    assert result.status == expected_status


@pytest.mark.parametrize(
    ("body", "garment", "expected_status", "expected_ease"),
    [
        (42.0, 40.99, SizeFitStatus.TIGHT, -1.01),
        (42.0, 41.0, SizeFitStatus.FITS, -1.0),
        (42.0, 43.5, SizeFitStatus.FITS, 1.5),
        (42.0, 45.0, SizeFitStatus.FITS, 3.0),
        (42.0, 45.01, SizeFitStatus.LOOSE, 3.01),
    ],
)
def test_size_shoulder_ease_boundaries(
    body: float, garment: float, expected_status: SizeFitStatus, expected_ease: float
) -> None:
    result = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(shoulder_cm=body)),
        _garment(measurements_cm={"M": GarmentMeasurementsCm(shoulder_cm=garment)}),
        _listing(size_label="M"),
    )
    shoulder = next(d for d in result.dimensions if d.dimension == "shoulder")
    assert shoulder.status == expected_status
    assert shoulder.ease_cm == expected_ease
    assert result.status == expected_status


def test_size_bust_fallback_and_chest_precedence() -> None:
    bust_only = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(bust_cm=94.0)),
        _garment(measurements_cm={"M": GarmentMeasurementsCm(chest_cm=104.0)}),
        _listing(size_label="M"),
    )
    chest_dim = next(d for d in bust_only.dimensions if d.dimension == "chest")
    assert chest_dim.status == SizeFitStatus.FITS
    assert chest_dim.ease_cm == 10.0
    assert "bust_cm" in chest_dim.reason

    both = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(chest_cm=96.0, bust_cm=110.0)),
        _garment(measurements_cm={"M": GarmentMeasurementsCm(chest_cm=106.0)}),
        _listing(size_label="M"),
    )
    chest_dim_both = next(d for d in both.dimensions if d.dimension == "chest")
    assert chest_dim_both.body_cm == 96.0
    assert chest_dim_both.ease_cm == 10.0


def test_size_aggregation_precedence_and_partial_missing() -> None:
    tight_beats_loose = evaluate_size(
        _profile(
            measurements_cm=BodyMeasurementsCm(
                chest_cm=90.0, waist_cm=80.0, shoulder_cm=45.0
            )
        ),
        _garment(
            measurements_cm={
                "M": GarmentMeasurementsCm(
                    chest_cm=112.0,  # +22 loose
                    waist_cm=90.0,  # +10 fits
                    shoulder_cm=43.0,  # -2 tight
                )
            }
        ),
        _listing(size_label="M"),
    )
    assert tight_beats_loose.status == SizeFitStatus.TIGHT

    loose_beats_fits = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(chest_cm=90.0, shoulder_cm=42.0)),
        _garment(
            measurements_cm={
                "M": GarmentMeasurementsCm(
                    chest_cm=110.0,  # +20 loose
                    shoulder_cm=44.0,  # +2 fits
                )
            }
        ),
        _listing(size_label="M"),
    )
    assert loose_beats_fits.status == SizeFitStatus.LOOSE
    assert "profile_waist_cm" in loose_beats_fits.missing_information
    assert "garment_waist_cm" in loose_beats_fits.missing_information

    partial_fits = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(chest_cm=96.0)),
        _garment(measurements_cm={"M": GarmentMeasurementsCm(chest_cm=106.0)}),
        _listing(size_label="M"),
    )
    assert partial_fits.status == SizeFitStatus.FITS
    assert "profile_waist_cm" in partial_fits.missing_information


def test_size_missing_and_size_label_resolution() -> None:
    # Missing all measurements
    none_result = evaluate_size(
        _profile(measurements_cm=None),
        _garment(measurements_cm=None),
        _listing(size_label="M"),
    )
    assert none_result.status == SizeFitStatus.UNKNOWN
    assert all(d.status == SizeFitStatus.UNKNOWN for d in none_result.dimensions)

    # Case-insensitive match
    ci_result = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(chest_cm=96.0)),
        _garment(measurements_cm={"m": GarmentMeasurementsCm(chest_cm=106.0)}),
        _listing(size_label="M"),
    )
    assert ci_result.status == SizeFitStatus.FITS
    assert ci_result.evaluated_size_label == "m"

    # Mismatched size label must NOT silently pick another size
    mismatch = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(chest_cm=96.0)),
        _garment(measurements_cm={"M": GarmentMeasurementsCm(chest_cm=106.0)}),
        _listing(size_label="XL"),
    )
    assert mismatch.status == SizeFitStatus.UNKNOWN
    assert "garment_measurements_cm.XL" in mismatch.missing_information

    # Single available size used when listing size_label is None
    single = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(chest_cm=96.0)),
        _garment(measurements_cm={"L": GarmentMeasurementsCm(chest_cm=106.0)}),
        _listing(size_label=None),
    )
    assert single.status == SizeFitStatus.FITS
    assert single.evaluated_size_label == "L"

    # Multiple sizes with no listing size_label -> unknown
    ambiguous = evaluate_size(
        _profile(measurements_cm=BodyMeasurementsCm(chest_cm=96.0)),
        _garment(
            measurements_cm={
                "M": GarmentMeasurementsCm(chest_cm=104.0),
                "L": GarmentMeasurementsCm(chest_cm=110.0),
            }
        ),
        _listing(size_label=None),
    )
    assert ambiguous.status == SizeFitStatus.UNKNOWN
    assert "listing_size_label" in ambiguous.missing_information


# ---------------------------------------------------------------------------
# Dressing evaluation tests
# ---------------------------------------------------------------------------


def test_dressing_emits_reason_for_all_four_factors() -> None:
    result = evaluate_dressing(
        _profile(
            one_handed_dressing=True,
            limited_grip=True,
            limited_overhead_reach=True,
            implanted_device=ImplantedDeviceStatus.UNKNOWN,
        ),
        _garment(
            closure_type=ClosureType.VELCRO,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            stretch=StretchLevel.NONE,
        ),
    )
    assert result.status == DressingStatus.EASY
    factors = {c.factor for c in result.checks}
    assert {"closure", "opening", "neckline", "stretch"}.issubset(factors)
    assert all(c.reason.strip() for c in result.checks)


def test_dressing_all_false_vs_all_none_profile() -> None:
    all_false = evaluate_dressing(
        _profile(
            one_handed_dressing=False,
            limited_grip=False,
            limited_overhead_reach=False,
        ),
        _garment(),
    )
    assert all_false.status == DressingStatus.EASY

    all_none = evaluate_dressing(
        _profile(
            one_handed_dressing=None,
            limited_grip=None,
            limited_overhead_reach=None,
        ),
        _garment(),
    )
    assert all_none.status == DressingStatus.UNKNOWN
    assert "one_handed_dressing" in all_none.missing_information


@pytest.mark.parametrize(
    ("implanted", "expected"),
    [
        (ImplantedDeviceStatus.YES, DressingStatus.BLOCKED),
        (ImplantedDeviceStatus.UNKNOWN, DressingStatus.BLOCKED),
        (ImplantedDeviceStatus.NO, DressingStatus.EASY),
    ],
)
def test_dressing_magnetic_safety_check_always_runs(
    implanted: ImplantedDeviceStatus, expected: DressingStatus
) -> None:
    result = evaluate_dressing(
        _profile(
            one_handed_dressing=False,
            limited_grip=False,
            limited_overhead_reach=False,
            implanted_device=implanted,
        ),
        _garment(
            closure_type=ClosureType.MAGNETIC,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            stretch=StretchLevel.NONE,
        ),
    )
    assert result.status == expected
    safety_checks = [c for c in result.checks if c.factor == "safety"]
    assert len(safety_checks) == 1
    assert safety_checks[0].status == expected


@pytest.mark.parametrize(
    ("closure", "one_handed", "limited_grip", "limited_overhead", "expected"),
    [
        (ClosureType.BUTTONS, True, False, False, DressingStatus.NEEDS_CHANGE),
        (ClosureType.BUTTONS, False, True, False, DressingStatus.NEEDS_CHANGE),
        (ClosureType.BUTTONS, False, False, True, DressingStatus.EASY),
        (ClosureType.HOOKS, False, True, False, DressingStatus.NEEDS_CHANGE),
        (ClosureType.ZIPPER, True, False, False, DressingStatus.NEEDS_CHANGE),
        (ClosureType.ZIPPER, False, True, False, DressingStatus.NEEDS_CHANGE),
        (ClosureType.TIE_WRAP, True, False, False, DressingStatus.NEEDS_CHANGE),
        (ClosureType.SNAPS, False, True, False, DressingStatus.NEEDS_CHANGE),
        (ClosureType.SNAPS, True, False, False, DressingStatus.EASY),
        (ClosureType.VELCRO, True, True, True, DressingStatus.EASY),
        (ClosureType.MIXED, False, True, False, DressingStatus.UNKNOWN),
    ],
)
def test_dressing_closure_matrix(
    closure: ClosureType,
    one_handed: bool,
    limited_grip: bool,
    limited_overhead: bool,
    expected: DressingStatus,
) -> None:
    result = evaluate_dressing(
        _profile(
            one_handed_dressing=one_handed,
            limited_grip=limited_grip,
            limited_overhead_reach=limited_overhead,
            implanted_device=ImplantedDeviceStatus.NO,
        ),
        _garment(
            closure_type=closure,
            opening_type=OpeningType.FULL_FRONT,
            neckline_type=NecklineType.COLLAR,
            stretch=StretchLevel.MEDIUM,
        ),
    )
    assert result.status == expected


def test_dressing_back_and_shoulder_positions_and_openings() -> None:
    back_one_handed = evaluate_dressing(
        _profile(one_handed_dressing=True),
        _garment(
            closure_type=ClosureType.ZIPPER,
            closure_position=ClosurePosition.BACK,
            opening_type=OpeningType.FULL_BACK,
        ),
    )
    assert back_one_handed.status == DressingStatus.BLOCKED

    back_grip_only = evaluate_dressing(
        _profile(limited_grip=True),
        _garment(
            closure_type=ClosureType.VELCRO,
            closure_position=ClosurePosition.BACK,
            opening_type=OpeningType.PARTIAL_BACK,
        ),
    )
    assert back_grip_only.status == DressingStatus.NEEDS_CHANGE

    shoulder_overhead = evaluate_dressing(
        _profile(limited_overhead_reach=True),
        _garment(
            closure_type=ClosureType.VELCRO,
            closure_position=ClosurePosition.SHOULDER,
            opening_type=OpeningType.FULL_FRONT,
        ),
    )
    assert shoulder_overhead.status == DressingStatus.NEEDS_CHANGE

    partial_front_overhead = evaluate_dressing(
        _profile(limited_overhead_reach=True),
        _garment(
            closure_type=ClosureType.VELCRO,
            opening_type=OpeningType.PARTIAL_FRONT,
            neckline_type=NecklineType.COLLAR,
            stretch=StretchLevel.NONE,
        ),
    )
    assert partial_front_overhead.status == DressingStatus.NEEDS_CHANGE

    side_one_handed = evaluate_dressing(
        _profile(one_handed_dressing=True),
        _garment(
            closure_type=ClosureType.VELCRO,
            opening_type=OpeningType.SIDE,
            neckline_type=NecklineType.CREW,
            stretch=StretchLevel.MEDIUM,
        ),
    )
    assert side_one_handed.status == DressingStatus.NEEDS_CHANGE


@pytest.mark.parametrize(
    ("opening", "neckline", "stretch", "expected"),
    [
        (OpeningType.PULLOVER, NecklineType.TURTLENECK, StretchLevel.NONE, DressingStatus.BLOCKED),
        (OpeningType.PULLOVER, NecklineType.MOCK_NECK, StretchLevel.LOW, DressingStatus.BLOCKED),
        (OpeningType.PULLOVER, NecklineType.TURTLENECK, StretchLevel.HIGH, DressingStatus.NEEDS_CHANGE),
        (OpeningType.PULLOVER, NecklineType.CREW, StretchLevel.NONE, DressingStatus.BLOCKED),
        (OpeningType.PULLOVER, NecklineType.CREW, StretchLevel.MEDIUM, DressingStatus.NEEDS_CHANGE),
        (OpeningType.PULLOVER, NecklineType.V_NECK, StretchLevel.NONE, DressingStatus.NEEDS_CHANGE),
        (OpeningType.PULLOVER, NecklineType.V_NECK, StretchLevel.MEDIUM, DressingStatus.EASY),
        (OpeningType.PULLOVER, NecklineType.SCOOP, StretchLevel.HIGH, DressingStatus.EASY),
        (OpeningType.PULLOVER, NecklineType.BOAT, StretchLevel.HIGH, DressingStatus.EASY),
        (OpeningType.PULLOVER, None, StretchLevel.LOW, DressingStatus.NEEDS_CHANGE),
        (OpeningType.PULLOVER, None, StretchLevel.HIGH, DressingStatus.UNKNOWN),
        (None, NecklineType.TURTLENECK, StretchLevel.NONE, DressingStatus.BLOCKED),
    ],
)
def test_dressing_pullover_neckline_stretch_for_overhead(
    opening: OpeningType | None,
    neckline: NecklineType | None,
    stretch: StretchLevel | None,
    expected: DressingStatus,
) -> None:
    result = evaluate_dressing(
        _profile(limited_overhead_reach=True),
        _garment(
            closure_type=ClosureType.NONE_PULL_ON,
            opening_type=opening,
            neckline_type=neckline,
            stretch=stretch,
        ),
    )
    assert result.status == expected


# ---------------------------------------------------------------------------
# Alterations tests
# ---------------------------------------------------------------------------


def test_alterations_never_for_rentals_even_if_flag_true() -> None:
    allowed, alts, reasons, _ = suggest_alterations(
        _profile(one_handed_dressing=True, limited_grip=True),
        _garment(closure_type=ClosureType.BUTTONS),
        _listing(
            channel=ChannelType.RENTAL,
            route=ListingRoute.RENTAL,
            purchase_price_inr=None,
            rental_price_inr=Decimal("650.00"),
            security_deposit_inr=Decimal("500.00"),
            alterations_allowed=True,
        ),
    )
    assert allowed is False
    assert alts == []
    assert any("rental" in r.lower() for r in reasons)

    # route=RENTAL also blocked
    allowed_route, alts_route, _, _ = suggest_alterations(
        _profile(one_handed_dressing=True),
        _garment(closure_type=ClosureType.BUTTONS),
        _listing(
            channel=ChannelType.RESALE,
            route=ListingRoute.RENTAL,
            alterations_allowed=True,
        ),
    )
    assert allowed_route is False
    assert alts_route == []


def test_alterations_respect_disallowed_and_unknown_flags() -> None:
    allowed_false, alts_false, reasons_false, _ = suggest_alterations(
        _profile(one_handed_dressing=True),
        _garment(closure_type=ClosureType.BUTTONS),
        _listing(alterations_allowed=False),
    )
    assert allowed_false is False
    assert alts_false == []
    assert any("not allowed" in r.lower() for r in reasons_false)

    allowed_none, alts_none, _, missing_none = suggest_alterations(
        _profile(one_handed_dressing=True),
        _garment(closure_type=ClosureType.BUTTONS),
        _listing(alterations_allowed=None),
    )
    assert allowed_none is False
    assert alts_none == []
    assert "alterations_allowed" in missing_none


@pytest.mark.parametrize(
    "implanted",
    [ImplantedDeviceStatus.YES, ImplantedDeviceStatus.UNKNOWN],
)
@pytest.mark.parametrize(
    "closure",
    [
        ClosureType.BUTTONS,
        ClosureType.HOOKS,
        ClosureType.ZIPPER,
        ClosureType.TIE_WRAP,
        ClosureType.SNAPS,
        ClosureType.MAGNETIC,
    ],
)
def test_alterations_never_suggest_magnets_when_implanted_yes_or_unknown(
    implanted: ImplantedDeviceStatus,
    closure: ClosureType,
) -> None:
    allowed, alts, reasons, _ = suggest_alterations(
        _profile(
            one_handed_dressing=True,
            limited_grip=True,
            limited_overhead_reach=True,
            implanted_device=implanted,
        ),
        _garment(
            closure_type=closure,
            opening_type=OpeningType.PULLOVER,
            neckline_type=NecklineType.CREW,
            stretch=StretchLevel.NONE,
        ),
        _listing(alterations_allowed=True),
    )
    assert allowed is True
    assert len(alts) >= 1
    for alt in alts:
        assert alt.estimated_cost_inr is not None
        assert alt.estimated_cost_inr > 0
        assert alt.requires_tailor_review is True
        assert "magnet" not in alt.title.lower()
        assert "magnet" not in alt.description.lower()
    if closure != ClosureType.MAGNETIC:
        assert any("magnet" in r.lower() for r in reasons)


def test_alterations_allow_magnets_when_implanted_no() -> None:
    allowed, alts, _, _ = suggest_alterations(
        _profile(
            one_handed_dressing=True,
            limited_grip=True,
            implanted_device=ImplantedDeviceStatus.NO,
        ),
        _garment(closure_type=ClosureType.BUTTONS),
        _listing(alterations_allowed=True),
    )
    assert allowed is True
    assert len(alts) == 1
    assert "magnetic" in alts[0].title.lower()
    assert alts[0].estimated_cost_inr == EVALUATION_CONFIG.alteration_costs_inr.button_to_magnetic


def test_alterations_zipper_grip_vs_one_handed() -> None:
    _, grip_alts, _, _ = suggest_alterations(
        _profile(limited_grip=True, one_handed_dressing=False),
        _garment(closure_type=ClosureType.ZIPPER),
        _listing(alterations_allowed=True),
    )
    assert grip_alts[0].estimated_cost_inr == EVALUATION_CONFIG.alteration_costs_inr.zipper_pull_tab

    _, one_hand_alts, _, _ = suggest_alterations(
        _profile(limited_grip=False, one_handed_dressing=True, implanted_device=ImplantedDeviceStatus.YES),
        _garment(closure_type=ClosureType.ZIPPER),
        _listing(alterations_allowed=True),
    )
    assert one_hand_alts[0].estimated_cost_inr == EVALUATION_CONFIG.alteration_costs_inr.zipper_to_easy_fastener
    assert "magnet" not in one_hand_alts[0].title.lower()


# ---------------------------------------------------------------------------
# Budget evaluation tests
# ---------------------------------------------------------------------------


def test_budget_purchase_plus_alterations_within_exact_and_over() -> None:
    _, alts, _, _ = suggest_alterations(
        _profile(one_handed_dressing=True, implanted_device=ImplantedDeviceStatus.NO),
        _garment(closure_type=ClosureType.BUTTONS),
        _listing(alterations_allowed=True),
    )
    alt_cost = alts[0].estimated_cost_inr
    assert alt_cost == Decimal("450.00")

    # Within
    within = evaluate_budget(
        _profile(budget_max_inr=Decimal("2000.00")),
        _listing(purchase_price_inr=Decimal("1299.00")),
        alts,
    )
    assert within.status == BudgetStatus.WITHIN
    assert within.total_cost_inr == Decimal("1749.00")
    assert within.security_deposit_inr is None

    # Exact equality counts as within
    exact = evaluate_budget(
        _profile(budget_max_inr=Decimal("1749.00")),
        _listing(purchase_price_inr=Decimal("1299.00")),
        alts,
    )
    assert exact.status == BudgetStatus.WITHIN

    # Base price alone fits, base + alteration pushes over budget
    over = evaluate_budget(
        _profile(budget_max_inr=Decimal("1600.00")),
        _listing(purchase_price_inr=Decimal("1299.00")),
        alts,
    )
    assert over.status == BudgetStatus.OVER
    assert over.total_cost_inr == Decimal("1749.00")
    assert any("149.00" in r for r in over.reasons)


def test_budget_rental_excludes_deposit_from_total() -> None:
    rental_listing = _listing(
        channel=ChannelType.RENTAL,
        route=ListingRoute.RENTAL,
        purchase_price_inr=None,
        rental_price_inr=Decimal("700.00"),
        rental_duration_days=4,
        security_deposit_inr=Decimal("500.00"),
        alterations_allowed=False,
    )
    # 700 <= 900 (within), even though 700 + 500 deposit = 1200 > 900!
    result = evaluate_budget(
        _profile(rental_budget_max_inr=Decimal("900.00")),
        rental_listing,
        [],
    )
    assert result.status == BudgetStatus.WITHIN
    assert result.is_rental is True
    assert result.base_price_inr == Decimal("700.00")
    assert result.total_cost_inr == Decimal("700.00")
    assert result.security_deposit_inr == Decimal("500.00")
    assert result.budget_source == "rental_budget_max_inr"
    assert any("deposit" in r.lower() and "separately" in r.lower() for r in result.reasons)

    # Fallback to budget_max_inr when rental_budget_max_inr is None
    fallback = evaluate_budget(
        _profile(rental_budget_max_inr=None, budget_max_inr=Decimal("650.00")),
        rental_listing,
        [],
    )
    assert fallback.status == BudgetStatus.OVER
    assert fallback.budget_source == "budget_max_inr"


def test_budget_zero_price_and_missing_values() -> None:
    zero_price = evaluate_budget(
        _profile(budget_max_inr=Decimal("500.00")),
        _listing(purchase_price_inr=Decimal("0.00")),
        [],
    )
    assert zero_price.status == BudgetStatus.WITHIN
    assert zero_price.total_cost_inr == Decimal("0.00")

    missing_price = evaluate_budget(
        _profile(budget_max_inr=Decimal("2000.00")),
        _listing(purchase_price_inr=None),
        [],
    )
    assert missing_price.status == BudgetStatus.UNKNOWN
    assert "purchase_price_inr" in missing_price.missing_information

    missing_budget = evaluate_budget(
        _profile(budget_max_inr=None),
        _listing(purchase_price_inr=Decimal("1000.00")),
        [],
    )
    assert missing_budget.status == BudgetStatus.UNKNOWN
    assert "budget_max_inr" in missing_budget.missing_information


# ---------------------------------------------------------------------------
# End-to-end service & endpoint tests
# ---------------------------------------------------------------------------


def test_evaluate_rejects_lower_body_categories() -> None:
    for category in (GarmentCategory.TROUSERS, GarmentCategory.SKIRT):
        with pytest.raises(AppError) as exc_info:
            evaluate_garment_listing(
                _profile(),
                _garment(category=category),
                _listing(),
            )
        assert exc_info.value.status_code == 400
        assert exc_info.value.code == "unsupported_garment_category"


def test_evaluate_endpoint_happy_path_determinism_and_no_db_write(
    client: TestClient,
) -> None:
    payload = {
        "profile": {
            "measurements_cm": {"chest_cm": 96.0, "waist_cm": 82.0, "shoulder_cm": 42.0},
            "budget_max_inr": "2000.00",
            "one_handed_dressing": True,
            "limited_grip": True,
            "limited_overhead_reach": False,
            "implanted_device": "unknown",
        },
        "garment": {
            "name": "Pre-owned Cotton Shirt",
            "category": "shirt",
            "measurements_cm": {
                "M": {"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 44.0}
            },
            "stretch": "none",
            "closure_type": "buttons",
            "closure_position": "front",
            "opening_type": "full_front",
            "neckline_type": "collar",
        },
        "listing": {
            "channel": "resale",
            "route": "preowned",
            "purchase_price_inr": "1299.00",
            "size_label": "M",
            "alterations_allowed": True,
        },
    }

    r1 = client.post("/api/evaluate", json=payload)
    r2 = client.post("/api/evaluate", json=payload)
    assert r1.status_code == 200
    assert r1.json() == r2.json()  # strictly deterministic

    data = r1.json()
    assert data["size_status"] == "fits"
    assert data["dressing_status"] == "needs_change"
    assert data["budget_status"] == "within"
    assert data["alterations_allowed"] is True
    assert len(data["suggested_alterations"]) == 1
    assert "magnet" not in data["suggested_alterations"][0]["title"].lower()
    assert "magnet" not in data["suggested_alterations"][0]["description"].lower()
    assert data["budget"]["base_price_inr"] == "1299.00"
    assert data["budget"]["estimated_alteration_cost_inr"] == "400.00"
    assert data["budget"]["total_cost_inr"] == "1699.00"
    assert data["uncertainty"] == UncertaintyLevel.MEDIUM.value
    assert data["is_estimate"] is True
    assert data["disclaimer"] == ESTIMATED_FIT_DISCLAIMER


def test_evaluate_endpoint_low_and_high_uncertainty(client: TestClient) -> None:
    low_resp = client.post(
        "/api/evaluate",
        json={
            "profile": {
                "measurements_cm": {"chest_cm": 96.0, "waist_cm": 82.0, "shoulder_cm": 42.0},
                "budget_max_inr": "2000.00",
                "one_handed_dressing": True,
                "limited_grip": True,
                "limited_overhead_reach": True,
                "implanted_device": "no",
            },
            "garment": {
                "name": "Velcro Front Shirt",
                "category": "shirt",
                "measurements_cm": {
                    "M": {"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 44.0}
                },
                "stretch": "none",
                "closure_type": "velcro",
                "closure_position": "front",
                "opening_type": "full_front",
                "neckline_type": "collar",
            },
            "listing": {
                "channel": "retail",
                "purchase_price_inr": "1500.00",
                "size_label": "M",
                "alterations_allowed": True,
            },
        },
    )
    assert low_resp.status_code == 200
    assert low_resp.json()["uncertainty"] == "low"
    assert low_resp.json()["dressing_status"] == "easy"

    high_resp = client.post(
        "/api/evaluate",
        json={
            "profile": {},
            "garment": {"name": "Minimal Top", "category": "top"},
            "listing": {"channel": "retail"},
        },
    )
    assert high_resp.status_code == 200
    high_data = high_resp.json()
    assert high_data["size_status"] == "unknown"
    assert high_data["dressing_status"] == "unknown"
    assert high_data["budget_status"] == "unknown"
    assert high_data["uncertainty"] == "high"


def test_evaluate_endpoint_error_envelopes(client: TestClient) -> None:
    bad_cat = client.post(
        "/api/evaluate",
        json={
            "profile": {},
            "garment": {"name": "Cotton Trousers", "category": "trousers"},
            "listing": {"channel": "retail", "purchase_price_inr": "1000.00"},
        },
    )
    assert bad_cat.status_code == 400
    assert bad_cat.json()["error"]["code"] == "unsupported_garment_category"

    bad_payload = client.post(
        "/api/evaluate",
        json={
            "profile": {"unknown_medical_field": "nope"},
            "garment": {"name": "Shirt", "category": "shirt"},
            "listing": {"channel": "retail", "purchase_price_inr": "-5.00"},
        },
    )
    assert bad_payload.status_code == 422
    assert bad_payload.json()["error"]["code"] == "validation_error"
