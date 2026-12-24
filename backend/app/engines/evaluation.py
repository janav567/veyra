"""Deterministic upper-body garment evaluation engine (Task J2).

Evaluates a (profile, garment, listing) tuple without any LLM calls or database
access, returning structured size, dressing, alteration, and budget assessments
with plain-language reasons.
"""

from decimal import Decimal

from app.core.errors import AppError
from app.engines.evaluation_config import (
    EVALUATION_CONFIG,
    EaseThresholdsCm,
    EvaluationConfig,
)
from app.models.enums import (
    BudgetStatus,
    ChannelType,
    ClosurePosition,
    ClosureType,
    DressingStatus,
    ImplantedDeviceStatus,
    ListingRoute,
    ModificationDifficulty,
    OpeningType,
    SizeFitStatus,
    UncertaintyLevel,
)
from app.schemas.common import ESTIMATED_FIT_DISCLAIMER, GarmentMeasurementsCm
from app.schemas.evaluation import (
    BudgetEvaluation,
    DressingCheck,
    DressingEvaluation,
    EvaluationResponse,
    SizeDimensionEvaluation,
    SizeEvaluation,
)
from app.schemas.garment import GarmentBase, GarmentListingBase
from app.schemas.profile import UserProfileBase
from app.schemas.recommendation import SuggestedAlteration

_TWO_PLACES = Decimal("0.01")

_DRESSING_SEVERITY: dict[DressingStatus, int] = {
    DressingStatus.EASY: 0,
    DressingStatus.UNKNOWN: 1,
    DressingStatus.NEEDS_CHANGE: 2,
    DressingStatus.BLOCKED: 3,
}


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _fmt_cm(value: float) -> str:
    return f"{value:g} cm"


def _fmt_inr(value: Decimal) -> str:
    return f"INR {value.quantize(_TWO_PLACES)}"


def _is_rental_listing(listing: GarmentListingBase) -> bool:
    return (
        listing.channel == ChannelType.RENTAL
        or listing.route == ListingRoute.RENTAL
    )


def _worst_dressing_status(statuses: list[DressingStatus]) -> DressingStatus:
    if not statuses:
        return DressingStatus.UNKNOWN
    return max(statuses, key=lambda s: _DRESSING_SEVERITY[s])


def _resolve_garment_size_measurements(
    garment: GarmentBase,
    listing: GarmentListingBase,
) -> tuple[str | None, GarmentMeasurementsCm | None, list[str], list[str]]:
    """Select garment measurements matching the listing size, if unambiguous."""
    all_sizes = garment.measurements_cm
    if not all_sizes:
        return (
            listing.size_label,
            None,
            ["Garment measurements are unavailable, so size fit is unknown."],
            ["garment_measurements_cm"],
        )

    if listing.size_label is not None:
        if listing.size_label in all_sizes:
            return listing.size_label, all_sizes[listing.size_label], [], []
        target_lower = listing.size_label.strip().lower()
        for label, meas in all_sizes.items():
            if label.strip().lower() == target_lower:
                return label, meas, [], []
        return (
            listing.size_label,
            None,
            [
                f"Garment measurements for listing size '{listing.size_label}' are "
                "not available, so size fit is unknown."
            ],
            [f"garment_measurements_cm.{listing.size_label}"],
        )

    if len(all_sizes) == 1:
        only_label, only_meas = next(iter(all_sizes.items()))
        return (
            only_label,
            only_meas,
            [f"Listing size is not specified; used the only available garment size '{only_label}'."],
            [],
        )

    return (
        None,
        None,
        [
            "Listing size is not specified and multiple garment sizes exist, "
            "so size fit is unknown."
        ],
        ["listing_size_label"],
    )


def _classify_ease(
    dimension: str,
    body_cm: float | None,
    garment_cm: float | None,
    thresholds: EaseThresholdsCm,
    rounding_digits: int,
    *,
    body_label: str | None = None,
) -> tuple[SizeDimensionEvaluation, list[str]]:
    missing: list[str] = []
    if body_cm is None:
        missing.append(f"profile_{dimension}_cm")
    if garment_cm is None:
        missing.append(f"garment_{dimension}_cm")

    if body_cm is None or garment_cm is None:
        if body_cm is None and garment_cm is None:
            reason = f"{dimension.capitalize()}: missing both body and garment measurements (unknown)."
        elif body_cm is None:
            reason = f"{dimension.capitalize()}: missing body measurement (unknown)."
        else:
            reason = f"{dimension.capitalize()}: missing garment measurement (unknown)."
        return (
            SizeDimensionEvaluation(
                dimension=dimension,  # type: ignore[arg-type]
                body_cm=body_cm,
                garment_cm=garment_cm,
                ease_cm=None,
                status=SizeFitStatus.UNKNOWN,
                reason=reason,
            ),
            missing,
        )

    ease_cm = round(garment_cm - body_cm, rounding_digits)
    if ease_cm < thresholds.tight_below_cm:
        status = SizeFitStatus.TIGHT
        verdict = f"tight (under {_fmt_cm(thresholds.tight_below_cm)} heuristic)"
    elif ease_cm > thresholds.loose_above_cm:
        status = SizeFitStatus.LOOSE
        verdict = f"loose (over {_fmt_cm(thresholds.loose_above_cm)} heuristic)"
    else:
        status = SizeFitStatus.FITS
        verdict = (
            f"fits (within {_fmt_cm(thresholds.tight_below_cm)} to "
            f"{_fmt_cm(thresholds.loose_above_cm)} heuristic)"
        )

    source_note = f" (using {body_label})" if body_label else ""
    reason = (
        f"{dimension.capitalize()}: garment {_fmt_cm(garment_cm)} minus body "
        f"{_fmt_cm(body_cm)}{source_note} = {_fmt_cm(ease_cm)} ease — {verdict}."
    )
    return (
        SizeDimensionEvaluation(
            dimension=dimension,  # type: ignore[arg-type]
            body_cm=body_cm,
            garment_cm=garment_cm,
            ease_cm=ease_cm,
            status=status,
            reason=reason,
        ),
        [],
    )


def evaluate_size(
    profile: UserProfileBase,
    garment: GarmentBase,
    listing: GarmentListingBase,
    config: EvaluationConfig = EVALUATION_CONFIG,
) -> SizeEvaluation:
    """Evaluate upper-body ease for chest, waist, and shoulder in centimetres."""
    size_label, g_meas, resolve_reasons, resolve_missing = (
        _resolve_garment_size_measurements(garment, listing)
    )
    b_meas = profile.measurements_cm

    body_chest = None
    chest_source = None
    if b_meas is not None:
        if b_meas.chest_cm is not None:
            body_chest = b_meas.chest_cm
        elif b_meas.bust_cm is not None:
            body_chest = b_meas.bust_cm
            chest_source = "bust_cm"

    body_waist = b_meas.waist_cm if b_meas is not None else None
    body_shoulder = b_meas.shoulder_cm if b_meas is not None else None

    garment_chest = g_meas.chest_cm if g_meas is not None else None
    garment_waist = g_meas.waist_cm if g_meas is not None else None
    garment_shoulder = g_meas.shoulder_cm if g_meas is not None else None

    chest_eval, chest_missing = _classify_ease(
        "chest",
        body_chest,
        garment_chest,
        config.chest_ease_cm,
        config.ease_rounding_digits,
        body_label=chest_source,
    )
    waist_eval, waist_missing = _classify_ease(
        "waist",
        body_waist,
        garment_waist,
        config.waist_ease_cm,
        config.ease_rounding_digits,
    )
    shoulder_eval, shoulder_missing = _classify_ease(
        "shoulder",
        body_shoulder,
        garment_shoulder,
        config.shoulder_ease_cm,
        config.ease_rounding_digits,
    )

    dimensions = [chest_eval, waist_eval, shoulder_eval]
    dim_statuses = [d.status for d in dimensions]
    known_statuses = [s for s in dim_statuses if s != SizeFitStatus.UNKNOWN]

    if not known_statuses:
        overall = SizeFitStatus.UNKNOWN
    elif SizeFitStatus.TIGHT in known_statuses:
        overall = SizeFitStatus.TIGHT
    elif SizeFitStatus.LOOSE in known_statuses:
        overall = SizeFitStatus.LOOSE
    else:
        overall = SizeFitStatus.FITS

    reasons = list(resolve_reasons) + [d.reason for d in dimensions]
    missing = _dedupe(resolve_missing + chest_missing + waist_missing + shoulder_missing)

    return SizeEvaluation(
        status=overall,
        evaluated_size_label=size_label,
        dimensions=dimensions,
        reasons=reasons,
        missing_information=missing,
    )


def evaluate_dressing(
    profile: UserProfileBase,
    garment: GarmentBase,
    config: EvaluationConfig = EVALUATION_CONFIG,
) -> DressingEvaluation:
    """Evaluate dressing ease from closure, opening, neckline, and stretch."""
    one_handed = profile.one_handed_dressing is True
    limited_grip = profile.limited_grip is True
    limited_overhead = profile.limited_overhead_reach is True

    active_needs: list[str] = []
    if one_handed:
        active_needs.append("one_handed_dressing")
    if limited_grip:
        active_needs.append("limited_grip")
    if limited_overhead:
        active_needs.append("limited_overhead_reach")

    missing: list[str] = []
    if profile.one_handed_dressing is None:
        missing.append("one_handed_dressing")
    if profile.limited_grip is None:
        missing.append("limited_grip")
    if profile.limited_overhead_reach is None:
        missing.append("limited_overhead_reach")

    checks: list[DressingCheck] = []
    closure = garment.closure_type
    position = garment.closure_position
    opening = garment.opening_type
    neckline = garment.neckline_type
    stretch = garment.stretch
    implanted = profile.implanted_device

    # Always run implanted-device safety check for existing magnetic closures.
    if closure == ClosureType.MAGNETIC:
        if implanted == ImplantedDeviceStatus.YES:
            checks.append(
                DressingCheck(
                    factor="safety",
                    status=DressingStatus.BLOCKED,
                    applies_to=["implanted_device"],
                    reason=(
                        "Safety: magnetic closure is blocked because an implanted "
                        "device is reported."
                    ),
                )
            )
        elif implanted == ImplantedDeviceStatus.UNKNOWN:
            missing.append("implanted_device")
            checks.append(
                DressingCheck(
                    factor="safety",
                    status=DressingStatus.BLOCKED,
                    applies_to=["implanted_device"],
                    reason=(
                        "Safety: magnetic closure is blocked until you confirm you "
                        "do not have an implanted device."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="safety",
                    status=DressingStatus.EASY,
                    applies_to=["implanted_device"],
                    reason=(
                        "Safety: magnetic closure is allowed because no implanted "
                        "device was reported."
                    ),
                )
            )

    # When no dressing barriers are set to True.
    if not active_needs:
        all_confirmed_false = (
            profile.one_handed_dressing is False
            and profile.limited_grip is False
            and profile.limited_overhead_reach is False
        )
        default_status = (
            DressingStatus.EASY if all_confirmed_false else DressingStatus.UNKNOWN
        )
        summary_suffix = (
            "no conflicting dressing needs were reported."
            if all_confirmed_false
            else "dressing needs are not fully specified."
        )
        checks.extend(
            [
                DressingCheck(
                    factor="closure",
                    status=(
                        DressingStatus.UNKNOWN
                        if closure is None
                        else (
                            DressingStatus.BLOCKED
                            if closure == ClosureType.MAGNETIC
                            and implanted != ImplantedDeviceStatus.NO
                            else default_status
                        )
                    ),
                    applies_to=[],
                    reason=(
                        f"Closure: unknown ({summary_suffix})"
                        if closure is None
                        else f"Closure ({closure.value}): {summary_suffix}"
                    ),
                ),
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.UNKNOWN if opening is None else default_status,
                    applies_to=[],
                    reason=(
                        f"Opening: unknown ({summary_suffix})"
                        if opening is None
                        else f"Opening ({opening.value}): {summary_suffix}"
                    ),
                ),
                DressingCheck(
                    factor="neckline",
                    status=DressingStatus.UNKNOWN if neckline is None else default_status,
                    applies_to=[],
                    reason=(
                        f"Neckline: unknown ({summary_suffix})"
                        if neckline is None
                        else f"Neckline ({neckline.value}): {summary_suffix}"
                    ),
                ),
                DressingCheck(
                    factor="stretch",
                    status=DressingStatus.UNKNOWN if stretch is None else default_status,
                    applies_to=[],
                    reason=(
                        f"Stretch: unknown ({summary_suffix})"
                        if stretch is None
                        else f"Stretch ({stretch.value}): {summary_suffix}"
                    ),
                ),
            ]
        )
        if closure is None:
            missing.append("closure_type")
        if opening is None:
            missing.append("opening_type")
        if neckline is None:
            missing.append("neckline_type")
        if stretch is None:
            missing.append("stretch")
        return DressingEvaluation(
            status=_worst_dressing_status([c.status for c in checks]),
            checks=checks,
            reasons=[c.reason for c in checks],
            missing_information=_dedupe(missing),
        )

    # 1. Closure check
    fine_motor_needs = [
        n for n in ("one_handed_dressing", "limited_grip") if n in active_needs
    ]
    if closure is None:
        missing.append("closure_type")
        checks.append(
            DressingCheck(
                factor="closure",
                status=DressingStatus.UNKNOWN,
                applies_to=active_needs,
                reason=(
                    "Closure: missing closure type, so fastening ease cannot be confirmed."
                ),
            )
        )
    elif closure == ClosureType.MAGNETIC:
        if implanted == ImplantedDeviceStatus.NO:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        "Closure (magnetic): snaps together easily with one hand or "
                        "limited grip."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.BLOCKED,
                    applies_to=["implanted_device"] + active_needs,
                    reason=(
                        "Closure (magnetic): blocked due to implanted device status "
                        f"('{implanted.value}')."
                    ),
                )
            )
    elif closure == ClosureType.VELCRO:
        checks.append(
            DressingCheck(
                factor="closure",
                status=DressingStatus.EASY,
                applies_to=active_needs,
                reason=(
                    "Closure (velcro): easy to fasten and open with one hand or "
                    "limited grip."
                ),
            )
        )
    elif closure == ClosureType.NONE_PULL_ON:
        checks.append(
            DressingCheck(
                factor="closure",
                status=DressingStatus.EASY,
                applies_to=active_needs,
                reason=(
                    "Closure (none_pull_on): no fasteners to grip or align; "
                    "overhead entry is checked via opening, neckline, and stretch."
                ),
            )
        )
    elif closure == ClosureType.SNAPS:
        if limited_grip:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=["limited_grip"],
                    reason=(
                        "Closure (snaps): standard snaps need pinch pressure, which "
                        "can be hard with limited grip."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        "Closure (snaps): generally easier than buttons for your "
                        "selected dressing needs."
                    ),
                )
            )
    elif closure == ClosureType.BUTTONS:
        if fine_motor_needs:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=fine_motor_needs,
                    reason=(
                        "Closure (buttons): buttons require fine grip and alignment, "
                        "which is difficult for "
                        f"{', '.join(fine_motor_needs)}."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        "Closure (buttons): buttons do not conflict with limited "
                        "overhead reach on their own."
                    ),
                )
            )
    elif closure == ClosureType.HOOKS:
        if fine_motor_needs:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=fine_motor_needs,
                    reason=(
                        "Closure (hooks): small hooks are hard to catch and fasten "
                        f"for {', '.join(fine_motor_needs)}."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        "Closure (hooks): hooks do not directly conflict with limited "
                        "overhead reach on their own."
                    ),
                )
            )
    elif closure == ClosureType.ZIPPER:
        if fine_motor_needs:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=fine_motor_needs,
                    reason=(
                        "Closure (zipper): small zipper pulls and aligning the pin "
                        f"are difficult for {', '.join(fine_motor_needs)}."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        "Closure (zipper): zipper does not directly conflict with "
                        "limited overhead reach unless positioned at the back."
                    ),
                )
            )
    elif closure == ClosureType.TIE_WRAP:
        if fine_motor_needs:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=fine_motor_needs,
                    reason=(
                        "Closure (tie_wrap): tying knots or bows is hard for "
                        f"{', '.join(fine_motor_needs)}."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        "Closure (tie_wrap): ties do not conflict with limited "
                        "overhead reach on their own."
                    ),
                )
            )
    else:  # MIXED or OTHER
        if fine_motor_needs:
            missing.append("closure_type_detail")
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.UNKNOWN,
                    applies_to=fine_motor_needs,
                    reason=(
                        f"Closure ({closure.value}): fastener details are unclear, "
                        "so ease cannot be confirmed."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="closure",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        f"Closure ({closure.value}): no direct conflict with limited "
                        "overhead reach."
                    ),
                )
            )

    # Secondary check: closure position (when provided)
    if position == ClosurePosition.BACK:
        if one_handed or limited_overhead:
            blocked_needs = [
                n
                for n in ("one_handed_dressing", "limited_overhead_reach")
                if n in active_needs
            ]
            checks.append(
                DressingCheck(
                    factor="closure_position",
                    status=DressingStatus.BLOCKED,
                    applies_to=blocked_needs,
                    reason=(
                        "Closure position (back): reaching behind the back conflicts "
                        f"with {', '.join(blocked_needs)}."
                    ),
                )
            )
        elif limited_grip:
            checks.append(
                DressingCheck(
                    factor="closure_position",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=["limited_grip"],
                    reason=(
                        "Closure position (back): back fasteners are harder to reach "
                        "and grip reliably."
                    ),
                )
            )
    elif position == ClosurePosition.SHOULDER and limited_overhead:
        checks.append(
            DressingCheck(
                factor="closure_position",
                status=DressingStatus.NEEDS_CHANGE,
                applies_to=["limited_overhead_reach"],
                reason=(
                    "Closure position (shoulder): shoulder fasteners require lifting "
                    "an arm; a front opening is easier."
                ),
            )
        )

    # Infer effective opening only when opening_type is missing and closure is pull-on.
    effective_opening = opening
    if effective_opening is None and closure == ClosureType.NONE_PULL_ON:
        effective_opening = OpeningType.PULLOVER

    # 2. Opening check
    if opening is None:
        missing.append("opening_type")
        if effective_opening == OpeningType.PULLOVER and limited_overhead:
            checks.append(
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=["limited_overhead_reach"],
                    reason=(
                        "Opening: not explicitly listed, but pull-on closure implies "
                        "overhead entry, which is difficult with limited overhead reach."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.UNKNOWN,
                    applies_to=active_needs,
                    reason=(
                        "Opening: missing opening type, so dressing pathway cannot "
                        "be confirmed."
                    ),
                )
            )
    elif opening == OpeningType.FULL_FRONT:
        checks.append(
            DressingCheck(
                factor="opening",
                status=DressingStatus.EASY,
                applies_to=active_needs,
                reason=(
                    "Opening (full_front): opens completely at the front, avoiding "
                    "overhead arm lifting."
                ),
            )
        )
    elif opening == OpeningType.WRAP:
        checks.append(
            DressingCheck(
                factor="opening",
                status=DressingStatus.EASY,
                applies_to=active_needs,
                reason=(
                    "Opening (wrap): wraps around the body without pulling over "
                    "the head."
                ),
            )
        )
    elif opening in config.back_openings:
        if one_handed or limited_overhead:
            blocked_needs = [
                n
                for n in ("one_handed_dressing", "limited_overhead_reach")
                if n in active_needs
            ]
            checks.append(
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.BLOCKED,
                    applies_to=blocked_needs,
                    reason=(
                        f"Opening ({opening.value}): back opening requires reaching "
                        f"behind you, which is blocked for {', '.join(blocked_needs)}."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=["limited_grip"],
                    reason=(
                        f"Opening ({opening.value}): back opening makes gripping and "
                        "fastening behind the body difficult."
                    ),
                )
            )
    elif opening == OpeningType.PARTIAL_FRONT:
        if limited_overhead:
            checks.append(
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=["limited_overhead_reach"],
                    reason=(
                        "Opening (partial_front): still requires pulling the garment "
                        "over the head; extending to a full-front opening would help."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        "Opening (partial_front): front access is manageable when "
                        "overhead reach is not limited."
                    ),
                )
            )
    elif opening == OpeningType.SIDE:
        side_needs = [
            n
            for n in ("limited_overhead_reach", "one_handed_dressing")
            if n in active_needs
        ]
        if side_needs:
            checks.append(
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=side_needs,
                    reason=(
                        "Opening (side): side openings can still be awkward to align "
                        f"or lift overhead for {', '.join(side_needs)}."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        "Opening (side): accessible for limited grip on its own."
                    ),
                )
            )
    elif opening in config.pullover_openings:
        if limited_overhead:
            if (
                neckline in config.wide_necklines
                and stretch in config.flexible_stretch
            ):
                checks.append(
                    DressingCheck(
                        factor="opening",
                        status=DressingStatus.EASY,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Opening ({opening.value}): although pull-on, the wide "
                            "neckline and stretch make entry easier (check comfort)."
                        ),
                    )
                )
            elif (
                neckline in (config.restrictive_necklines | config.standard_necklines)
                and stretch in config.low_or_no_stretch
            ):
                checks.append(
                    DressingCheck(
                        factor="opening",
                        status=DressingStatus.BLOCKED,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Opening ({opening.value}): pullover garment with a "
                            "non-wide neckline and low/no stretch requires lifting "
                            "arms overhead."
                        ),
                    )
                )
            elif (
                neckline is None
                and stretch in config.flexible_stretch
            ):
                checks.append(
                    DressingCheck(
                        factor="opening",
                        status=DressingStatus.UNKNOWN,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Opening ({opening.value}): stretchy pullover ease "
                            "depends on neckline width, which is missing."
                        ),
                    )
                )
            else:
                checks.append(
                    DressingCheck(
                        factor="opening",
                        status=DressingStatus.NEEDS_CHANGE,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Opening ({opening.value}): pullover style normally "
                            "goes over the head; a full-front or wrap opening is easier."
                        ),
                    )
                )
        elif one_handed and stretch in config.low_or_no_stretch:
            checks.append(
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=["one_handed_dressing"],
                    reason=(
                        f"Opening ({opening.value}): rigid pullover with low/no "
                        "stretch is harder to pull on with one hand."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="opening",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        f"Opening ({opening.value}): no overhead reach barrier "
                        "reported."
                    ),
                )
            )
    else:  # OTHER
        missing.append("opening_type_detail")
        checks.append(
            DressingCheck(
                factor="opening",
                status=DressingStatus.UNKNOWN,
                applies_to=active_needs,
                reason=(
                    f"Opening ({opening.value}): opening pathway is unclear, so "
                    "dressing ease cannot be confirmed."
                ),
            )
        )

    # 3. Neckline check
    if effective_opening in config.full_open_no_overhead:
        if neckline is None:
            missing.append("neckline_type")
            reason = (
                "Neckline: missing, but a full opening avoids pulling the garment "
                "over the head."
            )
        else:
            reason = (
                f"Neckline ({neckline.value}): does not need to pass over the head "
                f"because the garment has a {effective_opening.value} opening."
            )
        checks.append(
            DressingCheck(
                factor="neckline",
                status=DressingStatus.EASY,
                applies_to=active_needs,
                reason=reason,
            )
        )
    elif not limited_overhead:
        if neckline is None:
            missing.append("neckline_type")
            reason = (
                "Neckline: missing, though overhead reach is not reported as limited."
            )
        else:
            reason = (
                f"Neckline ({neckline.value}): no conflict reported without limited "
                "overhead reach."
            )
        checks.append(
            DressingCheck(
                factor="neckline",
                status=DressingStatus.EASY,
                applies_to=active_needs,
                reason=reason,
            )
        )
    elif effective_opening is None:
        if neckline is None:
            missing.append("neckline_type")
        checks.append(
            DressingCheck(
                factor="neckline",
                status=DressingStatus.UNKNOWN,
                applies_to=["limited_overhead_reach"],
                reason=(
                    "Neckline: cannot confirm overhead fit without knowing the "
                    "garment opening type."
                ),
            )
        )
    elif effective_opening in config.back_openings:
        if neckline is None:
            missing.append("neckline_type")
            reason = "Neckline: missing, and the back opening already blocks overhead reach."
        else:
            reason = (
                f"Neckline ({neckline.value}): back opening still requires awkward "
                "reach behind the neck and shoulders."
            )
        checks.append(
            DressingCheck(
                factor="neckline",
                status=DressingStatus.NEEDS_CHANGE,
                applies_to=["limited_overhead_reach"],
                reason=reason,
            )
        )
    elif effective_opening in config.partial_overhead_openings:
        if neckline is None or neckline not in (
            config.restrictive_necklines
            | config.standard_necklines
            | config.wide_necklines
        ):
            missing.append("neckline_type")
            checks.append(
                DressingCheck(
                    factor="neckline",
                    status=DressingStatus.UNKNOWN,
                    applies_to=["limited_overhead_reach"],
                    reason=(
                        "Neckline: missing or unspecified, so partial overhead entry "
                        "cannot be confirmed."
                    ),
                )
            )
        elif neckline in config.wide_necklines and stretch in config.flexible_stretch:
            checks.append(
                DressingCheck(
                    factor="neckline",
                    status=DressingStatus.EASY,
                    applies_to=["limited_overhead_reach"],
                    reason=(
                        f"Neckline ({neckline.value}): wide neckline with stretch "
                        "helps ease entry over the head."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="neckline",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=["limited_overhead_reach"],
                    reason=(
                        f"Neckline ({neckline.value}): with a {effective_opening.value} "
                        "opening, the neckline still needs to pass over the head."
                    ),
                )
            )
    else:  # Pullover / none with limited_overhead
        if neckline in config.restrictive_necklines:
            if stretch in config.low_or_no_stretch:
                checks.append(
                    DressingCheck(
                        factor="neckline",
                        status=DressingStatus.BLOCKED,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Neckline ({neckline.value}): high, narrow neckline with "
                            "little or no stretch is blocked for limited overhead reach."
                        ),
                    )
                )
            else:
                checks.append(
                    DressingCheck(
                        factor="neckline",
                        status=DressingStatus.NEEDS_CHANGE,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Neckline ({neckline.value}): high neckline on a pullover "
                            "still requires lifting arms overhead."
                        ),
                    )
                )
        elif neckline in config.standard_necklines:
            if stretch in config.low_or_no_stretch:
                checks.append(
                    DressingCheck(
                        factor="neckline",
                        status=DressingStatus.BLOCKED,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Neckline ({neckline.value}): standard neckline on a "
                            "low/no-stretch pullover is blocked for limited overhead reach."
                        ),
                    )
                )
            else:
                checks.append(
                    DressingCheck(
                        factor="neckline",
                        status=DressingStatus.NEEDS_CHANGE,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Neckline ({neckline.value}): pullover still requires "
                            "pulling over the head."
                        ),
                    )
                )
        elif neckline in config.wide_necklines:
            if stretch in config.flexible_stretch:
                checks.append(
                    DressingCheck(
                        factor="neckline",
                        status=DressingStatus.EASY,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Neckline ({neckline.value}): wide neckline with stretch "
                            "makes pulling on easier with limited overhead reach."
                        ),
                    )
                )
            elif stretch in config.low_or_no_stretch:
                checks.append(
                    DressingCheck(
                        factor="neckline",
                        status=DressingStatus.NEEDS_CHANGE,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Neckline ({neckline.value}): wide neckline helps, but "
                            "low/no stretch still requires overhead arm lift."
                        ),
                    )
                )
            else:
                checks.append(
                    DressingCheck(
                        factor="neckline",
                        status=DressingStatus.UNKNOWN,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            f"Neckline ({neckline.value}): wide neckline helps, but "
                            "stretch is unknown so overhead ease cannot be confirmed."
                        ),
                    )
                )
        else:
            missing.append("neckline_type")
            if stretch in config.low_or_no_stretch:
                checks.append(
                    DressingCheck(
                        factor="neckline",
                        status=DressingStatus.NEEDS_CHANGE,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            "Neckline: missing on a low/no-stretch pullover, so "
                            "overhead entry is likely difficult."
                        ),
                    )
                )
            else:
                checks.append(
                    DressingCheck(
                        factor="neckline",
                        status=DressingStatus.UNKNOWN,
                        applies_to=["limited_overhead_reach"],
                        reason=(
                            "Neckline: missing neckline type, so overhead dressing "
                            "ease cannot be confirmed."
                        ),
                    )
                )

    # 4. Stretch check
    if stretch is None:
        missing.append("stretch")
        if effective_opening in config.full_open_no_overhead and not limited_overhead:
            checks.append(
                DressingCheck(
                    factor="stretch",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        "Stretch: unknown, though the full opening makes entry easier "
                        "without relying on stretch."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="stretch",
                    status=DressingStatus.UNKNOWN,
                    applies_to=active_needs,
                    reason=(
                        "Stretch: missing fabric stretch level, so entry flexibility "
                        "cannot be confirmed."
                    ),
                )
            )
    elif stretch in config.flexible_stretch:
        checks.append(
            DressingCheck(
                factor="stretch",
                status=DressingStatus.EASY,
                applies_to=active_needs,
                reason=(
                    f"Stretch ({stretch.value}): provides helpful give when putting "
                    "the garment on and taking it off."
                ),
            )
        )
    else:  # NONE or LOW
        if effective_opening in config.full_open_no_overhead:
            checks.append(
                DressingCheck(
                    factor="stretch",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        f"Stretch ({stretch.value}): offers little give, though the "
                        f"{effective_opening.value} opening eases arm entry."
                    ),
                )
            )
        elif limited_overhead and effective_opening in config.pullover_openings:
            if neckline in (config.restrictive_necklines | config.standard_necklines):
                stretch_status = DressingStatus.BLOCKED
                stretch_reason = (
                    f"Stretch ({stretch.value}): little or no give on a pullover "
                    "with a non-wide neckline blocks limited overhead reach."
                )
            else:
                stretch_status = DressingStatus.NEEDS_CHANGE
                stretch_reason = (
                    f"Stretch ({stretch.value}): little or no give makes overhead "
                    "entry harder."
                )
            checks.append(
                DressingCheck(
                    factor="stretch",
                    status=stretch_status,
                    applies_to=["limited_overhead_reach"],
                    reason=stretch_reason,
                )
            )
        elif (
            (limited_overhead and effective_opening in config.partial_overhead_openings)
            or (one_handed and effective_opening in config.pullover_openings)
        ):
            checks.append(
                DressingCheck(
                    factor="stretch",
                    status=DressingStatus.NEEDS_CHANGE,
                    applies_to=active_needs,
                    reason=(
                        f"Stretch ({stretch.value}): low flexibility makes pulling "
                        "the garment on harder."
                    ),
                )
            )
        else:
            checks.append(
                DressingCheck(
                    factor="stretch",
                    status=DressingStatus.EASY,
                    applies_to=active_needs,
                    reason=(
                        f"Stretch ({stretch.value}): low stretch does not directly "
                        "block fastening or grip."
                    ),
                )
            )

    overall = _worst_dressing_status([c.status for c in checks])
    return DressingEvaluation(
        status=overall,
        checks=checks,
        reasons=[c.reason for c in checks],
        missing_information=_dedupe(missing),
    )


def suggest_alterations(
    profile: UserProfileBase,
    garment: GarmentBase,
    listing: GarmentListingBase,
    config: EvaluationConfig = EVALUATION_CONFIG,
) -> tuple[bool, list[SuggestedAlteration], list[str], list[str]]:
    """Suggest alterations only where allowed, never for rentals, and safely for magnets.

    Returns (alterations_allowed, alterations, reasons, missing_information).
    """
    reasons: list[str] = []
    missing: list[str] = []

    if _is_rental_listing(listing):
        reasons.append(
            "Alterations are never suggested for rental listings."
        )
        return False, [], reasons, missing

    if listing.alterations_allowed is False:
        reasons.append("Alterations are not allowed for this listing.")
        return False, [], reasons, missing

    if listing.alterations_allowed is None:
        missing.append("alterations_allowed")
        reasons.append(
            "Alterations are not suggested because this listing does not confirm "
            "that alterations are allowed."
        )
        return False, [], reasons, missing

    one_handed = profile.one_handed_dressing is True
    limited_grip = profile.limited_grip is True
    limited_overhead = profile.limited_overhead_reach is True
    fine_motor = one_handed or limited_grip
    magnets_allowed = profile.implanted_device == ImplantedDeviceStatus.NO
    costs = config.alteration_costs_inr

    alterations: list[SuggestedAlteration] = []
    closure = garment.closure_type
    opening = garment.opening_type
    position = garment.closure_position

    # Note magnet safety exclusion separately without mentioning magnets in
    # non-magnetic alteration recommendations.
    if not magnets_allowed and fine_motor and closure in {
        ClosureType.BUTTONS,
        ClosureType.HOOKS,
        ClosureType.ZIPPER,
        ClosureType.TIE_WRAP,
        ClosureType.SNAPS,
    }:
        missing_flag = profile.implanted_device == ImplantedDeviceStatus.UNKNOWN
        if missing_flag:
            missing.append("implanted_device")
            reasons.append(
                "Magnetic closures are not suggested because implanted_device is "
                "unknown; confirm 'no' before considering magnets."
            )
        else:
            reasons.append(
                "Magnetic closures are not suggested because an implanted device "
                "is reported."
            )

    # Existing magnetic closure conflict -> suggest non-magnetic replacement.
    if closure == ClosureType.MAGNETIC and not magnets_allowed:
        alterations.append(
            SuggestedAlteration(
                title="Replace existing closures with Velcro or easy-grip snaps",
                description=(
                    "Remove the existing concealed closures and swap them for "
                    "Velcro strips or large easy-grip snaps."
                ),
                difficulty=ModificationDifficulty.MODERATE,
                estimated_cost_inr=costs.replace_existing_magnetic,
                requires_tailor_review=True,
            )
        )

    # Closure alterations for one-handed dressing / limited grip.
    if fine_motor:
        if closure == ClosureType.BUTTONS:
            if magnets_allowed:
                alterations.append(
                    SuggestedAlteration(
                        title="Convert buttons to concealed magnetic snaps",
                        description=(
                            "Sew concealed magnetic snaps behind the placket and "
                            "reattach the outer buttons decoratively."
                        ),
                        difficulty=ModificationDifficulty.MODERATE,
                        estimated_cost_inr=costs.button_to_magnetic,
                        requires_tailor_review=True,
                    )
                )
            else:
                alterations.append(
                    SuggestedAlteration(
                        title="Replace buttons with larger easy-grip snaps or Velcro",
                        description=(
                            "Swap functional buttons for Velcro tabs or larger "
                            "easy-grip snaps while keeping outer buttons decorative."
                        ),
                        difficulty=ModificationDifficulty.MODERATE,
                        estimated_cost_inr=costs.button_to_non_magnetic,
                        requires_tailor_review=True,
                    )
                )
        elif closure == ClosureType.HOOKS:
            if magnets_allowed:
                alterations.append(
                    SuggestedAlteration(
                        title="Replace hooks with magnetic or Velcro closures",
                        description=(
                            "Replace small hooks and eyes with low-profile magnetic "
                            "snaps or soft Velcro tabs."
                        ),
                        difficulty=ModificationDifficulty.SIMPLE,
                        estimated_cost_inr=costs.hook_to_magnetic,
                        requires_tailor_review=True,
                    )
                )
            else:
                alterations.append(
                    SuggestedAlteration(
                        title="Replace hooks with Velcro or easy-grip snaps",
                        description=(
                            "Replace small hooks and eyes with soft Velcro tabs or "
                            "large easy-grip snaps."
                        ),
                        difficulty=ModificationDifficulty.SIMPLE,
                        estimated_cost_inr=costs.hook_to_non_magnetic,
                        requires_tailor_review=True,
                    )
                )
        elif closure == ClosureType.ZIPPER:
            if one_handed:
                if magnets_allowed:
                    alterations.append(
                        SuggestedAlteration(
                            title="Convert zipper to a magnetic or Velcro placket",
                            description=(
                                "Replace the separating zipper with a concealed "
                                "magnetic placket or easy-grip Velcro strip."
                            ),
                            difficulty=ModificationDifficulty.MODERATE,
                            estimated_cost_inr=costs.zipper_to_easy_fastener,
                            requires_tailor_review=True,
                        )
                    )
                else:
                    alterations.append(
                        SuggestedAlteration(
                            title="Convert zipper to a Velcro or snap placket",
                            description=(
                                "Replace the separating zipper with a soft Velcro "
                                "strip or large easy-grip snaps."
                            ),
                            difficulty=ModificationDifficulty.MODERATE,
                            estimated_cost_inr=costs.zipper_to_easy_fastener,
                            requires_tailor_review=True,
                        )
                    )
            elif limited_grip:
                alterations.append(
                    SuggestedAlteration(
                        title="Add an easy-grip zipper pull tab",
                        description=(
                            "Attach a larger loop or ring pull tab to the zipper "
                            "slider so it is easier to grasp."
                        ),
                        difficulty=ModificationDifficulty.SIMPLE,
                        estimated_cost_inr=costs.zipper_pull_tab,
                        requires_tailor_review=True,
                    )
                )
        elif closure == ClosureType.TIE_WRAP:
            if magnets_allowed:
                alterations.append(
                    SuggestedAlteration(
                        title="Replace tie fastenings with magnetic or Velcro wrap tabs",
                        description=(
                            "Swap narrow tie straps for sewn-in magnetic tabs or "
                            "adjustable Velcro strips."
                        ),
                        difficulty=ModificationDifficulty.SIMPLE,
                        estimated_cost_inr=costs.tie_to_magnetic,
                        requires_tailor_review=True,
                    )
                )
            else:
                alterations.append(
                    SuggestedAlteration(
                        title="Replace tie fastenings with Velcro or large snap tabs",
                        description=(
                            "Swap narrow tie straps for adjustable Velcro strips "
                            "or large easy-grip snaps."
                        ),
                        difficulty=ModificationDifficulty.SIMPLE,
                        estimated_cost_inr=costs.tie_to_non_magnetic,
                        requires_tailor_review=True,
                    )
                )
        elif closure == ClosureType.SNAPS and limited_grip:
            if magnets_allowed:
                alterations.append(
                    SuggestedAlteration(
                        title="Replace firm snaps with magnetic closures",
                        description=(
                            "Swap stiff pinch snaps for concealed magnetic closures "
                            "that self-align with less pressure."
                        ),
                        difficulty=ModificationDifficulty.MODERATE,
                        estimated_cost_inr=costs.snap_to_magnetic,
                        requires_tailor_review=True,
                    )
                )
            else:
                alterations.append(
                    SuggestedAlteration(
                        title="Replace firm snaps with soft Velcro strips",
                        description=(
                            "Swap stiff pinch snaps for soft Velcro strips that "
                            "require less pinch force."
                        ),
                        difficulty=ModificationDifficulty.SIMPLE,
                        estimated_cost_inr=costs.snap_to_non_magnetic,
                        requires_tailor_review=True,
                    )
                )

    # Opening alterations for overhead reach or back openings.
    if (
        opening in config.back_openings or position == ClosurePosition.BACK
    ) and (one_handed or limited_overhead or limited_grip):
        fastener_phrase = (
            "magnetic snaps or Velcro" if magnets_allowed else "Velcro or easy-grip snaps"
        )
        alterations.append(
            SuggestedAlteration(
                title="Add an accessible front opening and close back seam",
                description=(
                    "Where garment construction allows, ask a tailor to close the "
                    f"back opening and add a front placket with {fastener_phrase}."
                ),
                difficulty=ModificationDifficulty.PROFESSIONAL_ONLY,
                estimated_cost_inr=costs.relocate_back_closure,
                requires_tailor_review=True,
            )
        )
    elif limited_overhead and opening in (
        config.partial_overhead_openings | config.pullover_openings
    ):
        # Avoid suggesting opening conversion when a wide stretchy pullover is already easy.
        wide_flexible_pullover = (
            opening in config.pullover_openings
            and garment.neckline_type in config.wide_necklines
            and garment.stretch in config.flexible_stretch
        )
        if not wide_flexible_pullover:
            fastener_phrase = (
                "magnetic snaps or Velcro"
                if magnets_allowed
                else "Velcro or easy-grip snaps"
            )
            alterations.append(
                SuggestedAlteration(
                    title="Extend or convert to a full-front opening",
                    description=(
                        "Ask a tailor to open the front seam fully and finish it "
                        f"with {fastener_phrase} to avoid lifting arms overhead."
                    ),
                    difficulty=ModificationDifficulty.COMPLEX,
                    estimated_cost_inr=costs.add_or_extend_front_opening,
                    requires_tailor_review=True,
                )
            )

    if alterations:
        reasons.append(
            f"Suggested {len(alterations)} alteration(s) with sample INR cost estimates "
            "(confirm feasibility and exact pricing with a tailor)."
        )
    else:
        reasons.append("No dressing alterations are suggested for this garment.")

    return True, alterations, reasons, _dedupe(missing)


def evaluate_budget(
    profile: UserProfileBase,
    listing: GarmentListingBase,
    alterations: list[SuggestedAlteration],
) -> BudgetEvaluation:
    """Compare price/rental fee plus estimated alteration cost against budget.

    Rental security deposits are reported separately and excluded from the total.
    """
    is_rental = _is_rental_listing(listing)
    base_price = listing.rental_price_inr if is_rental else listing.purchase_price_inr
    deposit = listing.security_deposit_inr if is_rental else None

    alteration_total = sum(
        (alt.estimated_cost_inr for alt in alterations if alt.estimated_cost_inr is not None),
        Decimal("0.00"),
    ).quantize(_TWO_PLACES)

    budget_limit: Decimal | None = None
    budget_source = None
    if is_rental:
        if profile.rental_budget_max_inr is not None:
            budget_limit = profile.rental_budget_max_inr
            budget_source = "rental_budget_max_inr"
        elif profile.budget_max_inr is not None:
            budget_limit = profile.budget_max_inr
            budget_source = "budget_max_inr"
    else:
        if profile.budget_max_inr is not None:
            budget_limit = profile.budget_max_inr
            budget_source = "budget_max_inr"

    reasons: list[str] = []
    missing: list[str] = []

    price_name = "rental fee" if is_rental else "listing price"
    total_cost: Decimal | None = None
    if base_price is None:
        missing.append("rental_price_inr" if is_rental else "purchase_price_inr")
        reasons.append(f"Missing {price_name}, so total cost against budget is unknown.")
    else:
        total_cost = (base_price + alteration_total).quantize(_TWO_PLACES)

    if budget_limit is None:
        missing.append("rental_budget_max_inr" if is_rental else "budget_max_inr")
        reasons.append("No maximum budget provided, so budget status is unknown.")

    if total_cost is None or budget_limit is None:
        status = BudgetStatus.UNKNOWN
    elif total_cost <= budget_limit:
        status = BudgetStatus.WITHIN
        if alteration_total > Decimal("0.00"):
            reasons.append(
                f"Total {_fmt_inr(total_cost)} ({price_name} {_fmt_inr(base_price)} "
                f"+ sample alterations {_fmt_inr(alteration_total)}) is within "
                f"{budget_source} ({_fmt_inr(budget_limit)})."
            )
        else:
            reasons.append(
                f"Total {_fmt_inr(total_cost)} ({price_name} {_fmt_inr(base_price)}) "
                f"is within {budget_source} ({_fmt_inr(budget_limit)})."
            )
    else:
        status = BudgetStatus.OVER
        overage = (total_cost - budget_limit).quantize(_TWO_PLACES)
        if alteration_total > Decimal("0.00"):
            reasons.append(
                f"Total {_fmt_inr(total_cost)} ({price_name} {_fmt_inr(base_price)} "
                f"+ sample alterations {_fmt_inr(alteration_total)}) exceeds "
                f"{budget_source} ({_fmt_inr(budget_limit)}) by {_fmt_inr(overage)}."
            )
        else:
            reasons.append(
                f"Total {_fmt_inr(total_cost)} ({price_name} {_fmt_inr(base_price)}) "
                f"exceeds {budget_source} ({_fmt_inr(budget_limit)}) by {_fmt_inr(overage)}."
            )

    if deposit is not None:
        reasons.append(
            f"Refundable security deposit ({_fmt_inr(deposit)}) is shown separately "
            "and excluded from the budget total."
        )

    return BudgetEvaluation(
        status=status,
        currency="INR",
        is_rental=is_rental,
        base_price_inr=base_price.quantize(_TWO_PLACES) if base_price is not None else None,
        estimated_alteration_cost_inr=alteration_total,
        total_cost_inr=total_cost,
        budget_limit_inr=(
            budget_limit.quantize(_TWO_PLACES) if budget_limit is not None else None
        ),
        budget_source=budget_source,  # type: ignore[arg-type]
        security_deposit_inr=deposit.quantize(_TWO_PLACES) if deposit is not None else None,
        reasons=reasons,
        missing_information=_dedupe(missing),
    )


def evaluate_garment_listing(
    profile: UserProfileBase,
    garment: GarmentBase,
    listing: GarmentListingBase,
    config: EvaluationConfig = EVALUATION_CONFIG,
) -> EvaluationResponse:
    """Run deterministic upper-body evaluation across size, dressing, alterations, and budget."""
    if garment.category not in config.supported_categories:
        raise AppError(
            f"Garment category '{garment.category.value}' is not supported by the "
            "upper-body evaluator.",
            status_code=400,
            code="unsupported_garment_category",
            details={"category": garment.category.value},
        )

    size_eval = evaluate_size(profile, garment, listing, config=config)
    dressing_eval = evaluate_dressing(profile, garment, config=config)
    alterations_allowed, alterations, alt_reasons, alt_missing = suggest_alterations(
        profile, garment, listing, config=config
    )
    budget_eval = evaluate_budget(profile, listing, alterations)

    reasons = _dedupe(
        size_eval.reasons
        + dressing_eval.reasons
        + alt_reasons
        + budget_eval.reasons
    )
    missing = _dedupe(
        size_eval.missing_information
        + dressing_eval.missing_information
        + alt_missing
        + budget_eval.missing_information
    )

    if any(
        status == expected
        for status, expected in (
            (size_eval.status, SizeFitStatus.UNKNOWN),
            (dressing_eval.status, DressingStatus.UNKNOWN),
            (budget_eval.status, BudgetStatus.UNKNOWN),
        )
    ):
        uncertainty = UncertaintyLevel.HIGH
    elif missing:
        uncertainty = UncertaintyLevel.MEDIUM
    else:
        uncertainty = UncertaintyLevel.LOW

    return EvaluationResponse(
        size_status=size_eval.status,
        dressing_status=dressing_eval.status,
        budget_status=budget_eval.status,
        size=size_eval,
        dressing=dressing_eval,
        alterations_allowed=alterations_allowed,
        suggested_alterations=alterations,
        budget=budget_eval,
        reasons=reasons,
        missing_information=missing,
        uncertainty=uncertainty,
        is_estimate=True,
        disclaimer=ESTIMATED_FIT_DISCLAIMER,
    )
