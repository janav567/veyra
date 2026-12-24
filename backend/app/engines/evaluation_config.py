"""Central heuristic configuration for deterministic upper-body garment evaluation.

All numeric ease thresholds and sample alteration costs are heuristic estimates
kept in one place so they can be tuned consistently across the backend.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from app.models.enums import (
    GarmentCategory,
    NecklineType,
    OpeningType,
    StretchLevel,
)


@dataclass(frozen=True)
class EaseThresholdsCm:
    """Heuristic ease thresholds (garment_cm - body_cm) in centimetres.

    - ease < tight_below_cm   -> tight
    - tight_below_cm <= ease <= loose_above_cm -> fits
    - ease > loose_above_cm   -> loose
    """

    tight_below_cm: float
    loose_above_cm: float


@dataclass(frozen=True)
class SampleAlterationCostsInr:
    """Sample INR alteration cost estimates (heuristics, require tailor review)."""

    button_to_magnetic: Decimal = Decimal("450.00")
    button_to_non_magnetic: Decimal = Decimal("400.00")
    hook_to_magnetic: Decimal = Decimal("350.00")
    hook_to_non_magnetic: Decimal = Decimal("300.00")
    zipper_pull_tab: Decimal = Decimal("150.00")
    zipper_to_easy_fastener: Decimal = Decimal("500.00")
    tie_to_magnetic: Decimal = Decimal("350.00")
    tie_to_non_magnetic: Decimal = Decimal("300.00")
    snap_to_magnetic: Decimal = Decimal("400.00")
    snap_to_non_magnetic: Decimal = Decimal("350.00")
    replace_existing_magnetic: Decimal = Decimal("450.00")
    add_or_extend_front_opening: Decimal = Decimal("650.00")
    relocate_back_closure: Decimal = Decimal("850.00")


@dataclass(frozen=True)
class EvaluationConfig:
    """Single config object for all deterministic upper-body evaluation heuristics."""

    # Rounding precision for ease calculations avoids floating-point boundary noise.
    ease_rounding_digits: int = 2

    # Heuristic ease thresholds (garment minus body, cm) for upper-body garments.
    chest_ease_cm: EaseThresholdsCm = EaseThresholdsCm(
        tight_below_cm=4.0,
        loose_above_cm=16.0,
    )
    waist_ease_cm: EaseThresholdsCm = EaseThresholdsCm(
        tight_below_cm=4.0,
        loose_above_cm=16.0,
    )
    shoulder_ease_cm: EaseThresholdsCm = EaseThresholdsCm(
        tight_below_cm=-1.0,
        loose_above_cm=3.0,
    )

    # Garment categories supported by the upper-body evaluator.
    # Strictly lower-body categories (trousers, skirt) are excluded.
    supported_categories: frozenset[GarmentCategory] = frozenset(
        {
            GarmentCategory.TOP,
            GarmentCategory.SHIRT,
            GarmentCategory.DRESS,
            GarmentCategory.JACKET,
            GarmentCategory.BLAZER,
            GarmentCategory.COAT,
            GarmentCategory.OUTERWEAR,
            GarmentCategory.KNITWEAR,
            GarmentCategory.ETHNIC_WEAR,
            GarmentCategory.CO_ORD,
            GarmentCategory.JUMPSUIT,
            GarmentCategory.OTHER,
        }
    )

    # Neckline groupings (heuristics for overhead dressing reach).
    restrictive_necklines: frozenset[NecklineType] = frozenset(
        {
            NecklineType.TURTLENECK,
            NecklineType.MOCK_NECK,
        }
    )
    standard_necklines: frozenset[NecklineType] = frozenset(
        {
            NecklineType.CREW,
            NecklineType.COLLAR,
            NecklineType.SQUARE,
        }
    )
    wide_necklines: frozenset[NecklineType] = frozenset(
        {
            NecklineType.V_NECK,
            NecklineType.SCOOP,
            NecklineType.BOAT,
            NecklineType.WRAP,
            NecklineType.OFF_SHOULDER,
        }
    )

    # Opening groupings (heuristics for dressing pathway).
    full_open_no_overhead: frozenset[OpeningType] = frozenset(
        {
            OpeningType.FULL_FRONT,
            OpeningType.WRAP,
        }
    )
    back_openings: frozenset[OpeningType] = frozenset(
        {
            OpeningType.FULL_BACK,
            OpeningType.PARTIAL_BACK,
        }
    )
    pullover_openings: frozenset[OpeningType] = frozenset(
        {
            OpeningType.PULLOVER,
            OpeningType.NONE,
        }
    )
    partial_overhead_openings: frozenset[OpeningType] = frozenset(
        {
            OpeningType.PARTIAL_FRONT,
            OpeningType.SIDE,
        }
    )

    # Stretch groupings (heuristics for entry flexibility).
    flexible_stretch: frozenset[StretchLevel] = frozenset(
        {
            StretchLevel.MEDIUM,
            StretchLevel.HIGH,
        }
    )
    low_or_no_stretch: frozenset[StretchLevel] = frozenset(
        {
            StretchLevel.NONE,
            StretchLevel.LOW,
        }
    )

    # Sample INR alteration cost estimates.
    alteration_costs_inr: SampleAlterationCostsInr = field(
        default_factory=SampleAlterationCostsInr
    )


EVALUATION_CONFIG = EvaluationConfig()
