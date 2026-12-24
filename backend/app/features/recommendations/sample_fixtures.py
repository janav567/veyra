"""Contract-shaped sample garment + listing fixtures for Task J5.

Used only when no listings service / caller candidates are supplied.
All listings are marked `is_sample=True` and reuse GarmentBase/GarmentListingBase.
"""

from decimal import Decimal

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
from app.schemas.common import GarmentMeasurementsCm
from app.schemas.garment import GarmentBase, GarmentListingBase
from app.schemas.ranking import CandidateListingInput


def get_sample_candidate_listings() -> list[CandidateListingInput]:
    """Return a diverse, deterministic set of sample upper-body listings."""
    return [
        CandidateListingInput(
            id="sample-velcro-ivory-shirt",
            garment=GarmentBase(
                name="Easy-Fasten Ivory Linen Shirt",
                description="Full-front linen shirt with soft concealed Velcro tabs.",
                category=GarmentCategory.SHIRT,
                colour="ivory",
                material="100% linen",
                style="minimal",
                measurements_cm={
                    "M": GarmentMeasurementsCm(
                        chest_cm=106.0, waist_cm=92.0, shoulder_cm=44.0
                    )
                },
                stretch=StretchLevel.NONE,
                fit_type=FitType.RELAXED,
                closure_type=ClosureType.VELCRO,
                closure_position=ClosurePosition.FRONT,
                opening_type=OpeningType.FULL_FRONT,
                neckline_type=NecklineType.COLLAR,
                user_confirmed=True,
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RETAIL,
                route=ListingRoute.NEW,
                seller_name="Sample Adaptive Studio",
                purchase_price_inr=Decimal("1899.00"),
                condition=GarmentCondition.NEW_WITH_TAGS,
                size_label="M",
                alterations_allowed=True,
                is_sample=True,
            ),
        ),
        CandidateListingInput(
            id="sample-preowned-button-shirt",
            garment=GarmentBase(
                name="Pre-owned Ivory Cotton Button Shirt",
                description="Classic button-front cotton shirt suited for placket conversion.",
                category=GarmentCategory.SHIRT,
                colour="ivory",
                material="100% cotton",
                style="minimal",
                measurements_cm={
                    "M": GarmentMeasurementsCm(
                        chest_cm=106.0, waist_cm=92.0, shoulder_cm=44.0
                    )
                },
                stretch=StretchLevel.NONE,
                fit_type=FitType.RELAXED,
                closure_type=ClosureType.BUTTONS,
                closure_position=ClosurePosition.FRONT,
                opening_type=OpeningType.FULL_FRONT,
                neckline_type=NecklineType.COLLAR,
                user_confirmed=True,
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RESALE,
                route=ListingRoute.PREOWNED,
                seller_name="Sample Thrift Loop",
                purchase_price_inr=Decimal("1299.00"),
                condition=GarmentCondition.LIKE_NEW,
                size_label="M",
                alterations_allowed=True,
                is_sample=True,
            ),
        ),
        CandidateListingInput(
            id="sample-rental-sage-shirt",
            garment=GarmentBase(
                name="Sage Front-Open Linen Rental Shirt",
                description="Breathable collared shirt with front Velcro opening for rent.",
                category=GarmentCategory.SHIRT,
                colour="sage",
                material="linen blend",
                style="minimal",
                measurements_cm={
                    "M": GarmentMeasurementsCm(
                        chest_cm=106.0, waist_cm=92.0, shoulder_cm=44.0
                    )
                },
                stretch=StretchLevel.LOW,
                fit_type=FitType.RELAXED,
                closure_type=ClosureType.VELCRO,
                closure_position=ClosurePosition.FRONT,
                opening_type=OpeningType.FULL_FRONT,
                neckline_type=NecklineType.COLLAR,
                user_confirmed=True,
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RENTAL,
                route=ListingRoute.RENTAL,
                seller_name="Sample Rent Loop",
                rental_price_inr=Decimal("650.00"),
                rental_duration_days=4,
                security_deposit_inr=Decimal("500.00"),
                condition=GarmentCondition.LIKE_NEW,
                size_label="M",
                alterations_allowed=False,
                is_sample=True,
            ),
        ),
        CandidateListingInput(
            id="sample-navy-vneck-knit",
            garment=GarmentBase(
                name="Navy Stretchy V-Neck Knit Top",
                description="Soft high-stretch pullover with wide V-neck opening.",
                category=GarmentCategory.TOP,
                colour="navy",
                material="cotton elastane knit",
                style="everyday",
                measurements_cm={
                    "M": GarmentMeasurementsCm(
                        chest_cm=104.0, waist_cm=90.0, shoulder_cm=43.0
                    )
                },
                stretch=StretchLevel.HIGH,
                fit_type=FitType.REGULAR,
                closure_type=ClosureType.NONE_PULL_ON,
                closure_position=ClosurePosition.NONE,
                opening_type=OpeningType.PULLOVER,
                neckline_type=NecklineType.V_NECK,
                user_confirmed=True,
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RESALE,
                route=ListingRoute.PREOWNED,
                seller_name="Sample Wardrobe Exchange",
                purchase_price_inr=Decimal("999.00"),
                condition=GarmentCondition.GENTLY_USED,
                size_label="M",
                alterations_allowed=True,
                is_sample=True,
            ),
        ),
        CandidateListingInput(
            id="sample-unmeasured-cream-shirt",
            garment=GarmentBase(
                name="Cream Linen Shirt (Unmeasured)",
                description="Listing missing garment measurements — kept and flagged unknown.",
                category=GarmentCategory.SHIRT,
                colour="cream",
                material="linen",
                measurements_cm=None,
                stretch=StretchLevel.NONE,
                closure_type=ClosureType.VELCRO,
                closure_position=ClosurePosition.FRONT,
                opening_type=OpeningType.FULL_FRONT,
                neckline_type=NecklineType.COLLAR,
                user_confirmed=True,
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RETAIL,
                route=ListingRoute.NEW,
                seller_name="Sample Studio B",
                purchase_price_inr=Decimal("1599.00"),
                condition=GarmentCondition.NEW_WITH_TAGS,
                size_label="M",
                alterations_allowed=None,
                is_sample=True,
            ),
        ),
        CandidateListingInput(
            id="sample-magnetic-charcoal-shirt",
            garment=GarmentBase(
                name="Charcoal Magnetic-Front Shirt",
                description="Concealed magnetic placket (blocked when implanted device is yes or unknown).",
                category=GarmentCategory.SHIRT,
                colour="charcoal",
                material="cotton",
                measurements_cm={
                    "M": GarmentMeasurementsCm(
                        chest_cm=106.0, waist_cm=92.0, shoulder_cm=44.0
                    )
                },
                stretch=StretchLevel.NONE,
                closure_type=ClosureType.MAGNETIC,
                closure_position=ClosurePosition.FRONT,
                opening_type=OpeningType.FULL_FRONT,
                neckline_type=NecklineType.COLLAR,
                user_confirmed=True,
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RETAIL,
                route=ListingRoute.NEW,
                seller_name="Sample Adaptive Studio",
                purchase_price_inr=Decimal("2199.00"),
                condition=GarmentCondition.NEW_WITH_TAGS,
                size_label="M",
                alterations_allowed=True,
                is_sample=True,
            ),
        ),
        CandidateListingInput(
            id="sample-tight-slim-shirt",
            garment=GarmentBase(
                name="Slim-Fit Ivory Poplin Shirt",
                description="Narrow cut garment for testing tight-size exclusion.",
                category=GarmentCategory.SHIRT,
                colour="ivory",
                material="cotton poplin",
                measurements_cm={
                    "S": GarmentMeasurementsCm(
                        chest_cm=97.0, waist_cm=83.0, shoulder_cm=40.0
                    )
                },
                stretch=StretchLevel.NONE,
                closure_type=ClosureType.VELCRO,
                closure_position=ClosurePosition.FRONT,
                opening_type=OpeningType.FULL_FRONT,
                neckline_type=NecklineType.COLLAR,
                user_confirmed=True,
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RESALE,
                route=ListingRoute.PREOWNED,
                seller_name="Sample Thrift Loop",
                purchase_price_inr=Decimal("1100.00"),
                condition=GarmentCondition.GOOD,
                size_label="S",
                alterations_allowed=False,
                is_sample=True,
            ),
        ),
        CandidateListingInput(
            id="sample-overbudget-ivory-blazer",
            garment=GarmentBase(
                name="Atelier Ivory Linen Overshirt",
                description="Premium priced shirt for testing over-budget exclusion.",
                category=GarmentCategory.SHIRT,
                colour="ivory",
                material="heavy linen",
                measurements_cm={
                    "M": GarmentMeasurementsCm(
                        chest_cm=108.0, waist_cm=94.0, shoulder_cm=44.0
                    )
                },
                stretch=StretchLevel.NONE,
                closure_type=ClosureType.VELCRO,
                closure_position=ClosurePosition.FRONT,
                opening_type=OpeningType.FULL_FRONT,
                neckline_type=NecklineType.COLLAR,
                user_confirmed=True,
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RETAIL,
                route=ListingRoute.NEW,
                seller_name="Sample Atelier",
                purchase_price_inr=Decimal("6900.00"),
                condition=GarmentCondition.NEW_WITH_TAGS,
                size_label="M",
                alterations_allowed=False,
                is_sample=True,
            ),
        ),
        CandidateListingInput(
            id="sample-backzip-turtleneck",
            garment=GarmentBase(
                name="Ivory Back-Zip Turtleneck Knit",
                description="Back-zip pullover turtleneck blocked for one-handed or overhead barriers.",
                category=GarmentCategory.KNITWEAR,
                colour="ivory",
                material="wool blend",
                measurements_cm={
                    "M": GarmentMeasurementsCm(
                        chest_cm=106.0, waist_cm=92.0, shoulder_cm=44.0
                    )
                },
                stretch=StretchLevel.NONE,
                closure_type=ClosureType.ZIPPER,
                closure_position=ClosurePosition.BACK,
                opening_type=OpeningType.FULL_BACK,
                neckline_type=NecklineType.TURTLENECK,
                user_confirmed=True,
            ),
            listing=GarmentListingBase(
                channel=ChannelType.RETAIL,
                route=ListingRoute.NEW,
                seller_name="Sample Knit Co",
                purchase_price_inr=Decimal("1400.00"),
                condition=GarmentCondition.NEW_WITH_TAGS,
                size_label="M",
                alterations_allowed=False,
                is_sample=True,
            ),
        ),
    ]
