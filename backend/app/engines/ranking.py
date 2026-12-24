"""Deterministic listing ranking engine reusing J2 evaluations (Task J5).

Rules:
- Exclude options where dressing is `blocked`, size is `tight`, or budget is `over`,
  returning them in `excluded` with plain-language reasons.
- Keep `unknown` options in `recommendations`, explicitly flagged.
- Rank remaining recommendations by style similarity (category, colour, neckline)
  descending, then total cost (INR, including sample alterations) ascending.
"""

from decimal import Decimal

from app.engines.evaluation import evaluate_garment_listing
from app.engines.evaluation_config import EVALUATION_CONFIG, EvaluationConfig
from app.features.recommendations.sample_fixtures import get_sample_candidate_listings
from app.models.enums import BudgetStatus, DressingStatus, SizeFitStatus
from app.schemas.common import ESTIMATED_FIT_DISCLAIMER
from app.schemas.garment import GarmentBase
from app.schemas.profile import UserProfileBase
from app.schemas.ranking import (
    ALTERATION_PREVIEW_NOTICE,
    CandidateListingInput,
    RankedListingItem,
    RankingResponse,
)
from app.schemas.recommendation import ReferenceGarmentAnalysis

# Lightweight colour families for partial similarity (0.5 match)
_COLOUR_FAMILIES: dict[str, str] = {
    "ivory": "off_white",
    "cream": "off_white",
    "off-white": "off_white",
    "off white": "off_white",
    "ecru": "off_white",
    "white": "off_white",
    "beige": "neutral_warm",
    "sand": "neutral_warm",
    "taupe": "neutral_warm",
    "khaki": "neutral_warm",
    "brown": "neutral_warm",
    "black": "dark_neutral",
    "charcoal": "dark_neutral",
    "grey": "dark_neutral",
    "gray": "dark_neutral",
    "navy": "blue",
    "blue": "blue",
    "denim": "blue",
    "sky blue": "blue",
    "sage": "green",
    "olive": "green",
    "forest": "green",
    "forest green": "green",
    "green": "green",
    "rose": "pink_red",
    "blush": "pink_red",
    "pink": "pink_red",
    "red": "pink_red",
    "burgundy": "pink_red",
    "maroon": "pink_red",
}


def compute_style_similarity(
    reference: ReferenceGarmentAnalysis,
    garment: GarmentBase,
) -> tuple[float, list[str]]:
    """Compute deterministic style similarity across category, colour, and neckline."""
    scores: list[float] = []
    reasons: list[str] = []

    # Category
    if reference.category is not None:
        if garment.category == reference.category:
            scores.append(1.0)
            reasons.append(f"Category matches ({garment.category.value}).")
        else:
            scores.append(0.0)
            reasons.append(
                f"Category differs (reference: {reference.category.value}, "
                f"option: {garment.category.value})."
            )

    # Colour
    if reference.colour and reference.colour.strip():
        ref_col = reference.colour.strip().lower()
        gar_col = (garment.colour or "").strip().lower()
        if not gar_col:
            scores.append(0.0)
            reasons.append("Option colour is missing.")
        elif gar_col == ref_col:
            scores.append(1.0)
            reasons.append(f"Colour matches ({gar_col}).")
        elif (
            _COLOUR_FAMILIES.get(ref_col)
            and _COLOUR_FAMILIES.get(ref_col) == _COLOUR_FAMILIES.get(gar_col)
        ):
            scores.append(0.5)
            reasons.append(
                f"Colour is in the same family (reference: {ref_col}, option: {gar_col})."
            )
        else:
            scores.append(0.0)
            reasons.append(
                f"Colour differs (reference: {ref_col}, option: {gar_col})."
            )

    # Neckline
    if reference.neckline_type is not None:
        if garment.neckline_type is None:
            scores.append(0.0)
            reasons.append("Option neckline is missing.")
        elif garment.neckline_type == reference.neckline_type:
            scores.append(1.0)
            reasons.append(f"Neckline matches ({garment.neckline_type.value}).")
        else:
            scores.append(0.0)
            reasons.append(
                f"Neckline differs (reference: {reference.neckline_type.value}, "
                f"option: {garment.neckline_type.value})."
            )

    if not scores:
        return 0.0, ["No reference style attributes provided for comparison."]

    return round(sum(scores) / len(scores), 4), reasons


def _sort_key(item: RankedListingItem) -> tuple[float, int, Decimal, str]:
    has_no_cost = 1 if item.total_cost_inr is None else 0
    cost_val = item.total_cost_inr if item.total_cost_inr is not None else Decimal("0.00")
    return (-item.style_similarity_score, has_no_cost, cost_val, item.id)


def rank_listings(
    *,
    profile: UserProfileBase,
    reference: ReferenceGarmentAnalysis,
    candidates: list[CandidateListingInput] | None = None,
    limit: int = 10,
    config: EvaluationConfig = EVALUATION_CONFIG,
) -> RankingResponse:
    """Evaluate, filter, flag unknowns, and rank candidate listings."""
    using_sample_fixtures = not candidates
    source_candidates = (
        get_sample_candidate_listings() if using_sample_fixtures else candidates
    )

    recommendations: list[RankedListingItem] = []
    excluded: list[RankedListingItem] = []

    for candidate in source_candidates:
        evaluation = evaluate_garment_listing(
            profile=profile,
            garment=candidate.garment,
            listing=candidate.listing,
            config=config,
        )
        style_score, style_reasons = compute_style_similarity(
            reference, candidate.garment
        )

        exclusion_reasons: list[str] = []
        if evaluation.dressing_status == DressingStatus.BLOCKED:
            blocked_details = [
                c.reason
                for c in evaluation.dressing.checks
                if c.status == DressingStatus.BLOCKED
            ]
            summary = blocked_details[0] if blocked_details else "Dressing is blocked."
            exclusion_reasons.append(f"Excluded (blocked dressing): {summary}")
        if evaluation.size_status == SizeFitStatus.TIGHT:
            tight_details = [
                d.reason
                for d in evaluation.size.dimensions
                if d.status == SizeFitStatus.TIGHT
            ]
            summary = tight_details[0] if tight_details else "Garment size is tight."
            exclusion_reasons.append(f"Excluded (tight size): {summary}")
        if evaluation.budget_status == BudgetStatus.OVER:
            over_detail = (
                evaluation.budget.reasons[0]
                if evaluation.budget.reasons
                else "Total exceeds budget."
            )
            exclusion_reasons.append(f"Excluded (over budget): {over_detail}")

        unknown_flags: list[str] = []
        if evaluation.size_status == SizeFitStatus.UNKNOWN:
            unknown_flags.append("size_unknown")
        if evaluation.dressing_status == DressingStatus.UNKNOWN:
            unknown_flags.append("dressing_unknown")
        if evaluation.budget_status == BudgetStatus.UNKNOWN:
            unknown_flags.append("budget_unknown")

        alteration_note = (
            ALTERATION_PREVIEW_NOTICE if evaluation.suggested_alterations else None
        )

        item = RankedListingItem(
            id=candidate.id,
            garment=candidate.garment,
            listing=candidate.listing,
            evaluation=evaluation,
            style_similarity_score=style_score,
            style_similarity_reasons=style_reasons,
            total_cost_inr=evaluation.budget.total_cost_inr,
            has_unknowns=bool(unknown_flags),
            unknown_flags=unknown_flags,
            excluded=bool(exclusion_reasons),
            exclusion_reasons=exclusion_reasons,
            alteration_preview_note=alteration_note,
        )

        if item.excluded:
            excluded.append(item)
        else:
            recommendations.append(item)

    recommendations.sort(key=_sort_key)
    excluded.sort(key=lambda item: item.id)

    return RankingResponse(
        using_sample_fixtures=using_sample_fixtures,
        recommendations=recommendations[:limit],
        excluded=excluded,
        alteration_preview_notice=ALTERATION_PREVIEW_NOTICE,
        disclaimer=ESTIMATED_FIT_DISCLAIMER,
    )
