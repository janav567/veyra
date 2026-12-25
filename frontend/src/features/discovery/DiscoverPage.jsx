import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  LoadingState,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import {
  fetchListings,
  rankRecommendations,
  resolveListingImageUrl,
} from "../../services/api";
import { useJourney } from "../journey/JourneyContext";
import { toEvaluationProfilePayload } from "../profile/profileStorage";

const MAX_COMPARE_SELECTION = 3;
const VALID_ROUTE_FILTERS = new Set(["all", "own", "preowned", "rental", "new"]);

const ROUTE_FILTER_OPTIONS = [
  { value: "all", label: "All routes" },
  { value: "own", label: "Adapt Existing" },
  { value: "preowned", label: "Pre-owned" },
  { value: "rental", label: "Rent" },
  { value: "new", label: "Buy New" },
];

const ROUTE_BADGE_LABELS = {
  own: "Adapt Existing",
  preowned: "Pre-owned",
  rental: "Rent",
  new: "Buy New",
};

function verdictTone(status) {
  switch (status) {
    case "fits":
    case "easy":
    case "within":
      return "success";
    case "needs_change":
    case "loose":
      return "warning";
    case "blocked":
    case "tight":
    case "over":
      return "danger";
    default:
      return "neutral";
  }
}

function formatLabel(value) {
  if (!value) return "Unknown";
  return value.replace(/_/g, " ");
}

function formatInr(value) {
  if (value === null || value === undefined) return "Not listed";
  return `INR ${Number(value).toFixed(2)}`;
}

function toCandidateInput(listingRow) {
  const g = listingRow.garment || {};
  return {
    id: listingRow.id,
    garment: {
      name: g.name,
      description: g.description ?? null,
      category: g.category,
      brand: g.brand ?? null,
      images: g.images ?? null,
      colour: g.colour ?? null,
      material: g.material ?? null,
      style: g.style ?? null,
      occasion: g.occasion ?? null,
      available_sizes: g.available_sizes ?? null,
      measurements_cm: g.measurements_cm ?? null,
      stretch: g.stretch ?? null,
      fit_type: g.fit_type ?? null,
      closure_type: g.closure_type ?? null,
      closure_position: g.closure_position ?? null,
      opening_type: g.opening_type ?? null,
      neckline_type: g.neckline_type ?? null,
      field_confidence: g.field_confidence ?? null,
      user_confirmed: g.user_confirmed ?? null,
      accessibility_features: g.accessibility_features ?? null,
      is_adaptive: g.is_adaptive ?? null,
      has_tag_free_finish: g.has_tag_free_finish ?? null,
      is_seated_fit_friendly: g.is_seated_fit_friendly ?? null,
    },
    listing: {
      channel: listingRow.channel,
      route: listingRow.route ?? null,
      alterations_allowed: listingRow.alterations_allowed ?? null,
      is_sample: Boolean(listingRow.is_sample),
      seller_name: listingRow.seller_name ?? null,
      listing_url: listingRow.listing_url ?? null,
      currency: listingRow.currency || "INR",
      purchase_price_inr: listingRow.purchase_price_inr ?? null,
      rental_price_inr: listingRow.rental_price_inr ?? null,
      rental_duration_days: listingRow.rental_duration_days ?? null,
      security_deposit_inr: listingRow.security_deposit_inr ?? null,
      condition: listingRow.condition ?? null,
      size_label: listingRow.size_label ?? null,
      availability_status: listingRow.availability_status || "available",
      stock_quantity: listingRow.stock_quantity ?? null,
      notes: listingRow.notes ?? null,
    },
  };
}

function ShopGarmentCard({
  rankedItem,
  isSelected,
  atSelectionLimit,
  onToggleSelect,
}) {
  const [reasonsOpen, setReasonsOpen] = useState(false);

  const garment = rankedItem.garment || {};
  const listing = rankedItem.listing || {};
  const evaluation = rankedItem.evaluation || {};
  const imageUrl = resolveListingImageUrl(garment.images?.[0]);
  const isRental = listing.channel === "rental" || listing.route === "rental";
  const priceValue = isRental
    ? listing.rental_price_inr
    : listing.purchase_price_inr;
  const alterations = evaluation.suggested_alterations || [];
  const isClosestYes =
    !rankedItem.excluded &&
    evaluation.dressing_status === "needs_change" &&
    alterations.length > 0;
  const reasons = evaluation.reasons || [];

  return (
    <article
      className={`flex flex-col overflow-hidden rounded-2xl border bg-surface transition-colors ${
        isSelected
          ? "border-forest ring-2 ring-forest/25"
          : isClosestYes
            ? "border-forest/70 ring-1 ring-forest/15"
            : "border-sand/90"
      }`}
    >
      {/* Image-led product header */}
      <div className="relative aspect-[4/5] w-full bg-ivory border-b border-sand/60 overflow-hidden">
        {imageUrl ? (
          <img
            src={imageUrl}
            alt={garment.name || "Garment listing"}
            className="h-full w-full object-contain p-4"
            loading="lazy"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center p-6 text-center text-xs text-charcoal-muted">
            No listing image
          </div>
        )}

        <div className="absolute top-3 left-3 right-3 flex flex-wrap items-start justify-between gap-1.5">
          <div className="flex flex-wrap gap-1.5">
            <Badge tone="accent">
              {ROUTE_BADGE_LABELS[listing.route] ||
                formatLabel(listing.route || listing.channel)}
            </Badge>
            {rankedItem.id === "user-own-garment" ||
            (!listing.is_sample && listing.route === "own") ? (
              <Badge tone="solid">Your Own Garment</Badge>
            ) : (
              listing.is_sample && <Badge tone="neutral">Sample Listing</Badge>
            )}
          </div>
          {isClosestYes && (
            <Badge tone="solid">The Closest Yes</Badge>
          )}
        </div>
      </div>

      {/* Product body */}
      <div className="flex flex-1 flex-col gap-3.5 p-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="font-serif text-xl font-normal text-charcoal leading-snug">
              {garment.name}
            </h3>
            <p className="mt-1 text-xs text-charcoal-muted">
              {formatLabel(garment.category)} · Size{" "}
              {listing.size_label || "Not listed"} · Style{" "}
              {Math.round((rankedItem.style_similarity_score || 0) * 100)}%
            </p>
          </div>
          <div className="text-right shrink-0">
            <p className="text-sm font-semibold text-charcoal">
              {formatInr(priceValue)}
            </p>
            <p className="text-[11px] text-charcoal-muted">
              {isRental ? "Rental fee" : "Price"}
            </p>
          </div>
        </div>

        {/* Deposit and alteration cost kept separate */}
        {(isRental &&
          listing.security_deposit_inr !== null &&
          listing.security_deposit_inr !== undefined) ||
        Number(evaluation.budget?.estimated_alteration_cost_inr) > 0 ? (
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-charcoal-muted">
            {Number(evaluation.budget?.estimated_alteration_cost_inr) > 0 && (
              <span>
                Est. alteration:{" "}
                <strong className="text-charcoal">
                  {formatInr(evaluation.budget.estimated_alteration_cost_inr)}
                </strong>
              </span>
            )}
            {isRental &&
              listing.security_deposit_inr !== null &&
              listing.security_deposit_inr !== undefined && (
                <span className="text-amber-900">
                  Deposit (separate):{" "}
                  <strong>{formatInr(listing.security_deposit_inr)}</strong>
                </span>
              )}
          </div>
        ) : null}

        {/* Compact size, dressing, and budget swing tags */}
        <div className="flex flex-wrap gap-1.5">
          <Badge swingTag tone={verdictTone(evaluation.size_status)}>
            Size: {formatLabel(evaluation.size_status)}
          </Badge>
          <Badge swingTag tone={verdictTone(evaluation.dressing_status)}>
            Dressing: {formatLabel(evaluation.dressing_status)}
          </Badge>
          <Badge swingTag tone={verdictTone(evaluation.budget_status)}>
            Budget: {formatLabel(evaluation.budget_status)}
          </Badge>
        </div>

        {rankedItem.has_unknowns && (
          <p className="text-xs text-amber-900">
            Unknowns flagged:{" "}
            {(rankedItem.unknown_flags || []).map(formatLabel).join(", ")}
          </p>
        )}

        {/* Strongest emphasis for Closest Yes items: state the one change and cost */}
        {isClosestYes && (
          <div className="rounded-xl border border-forest/35 bg-forest/8 p-3.5 text-xs space-y-1">
            <p className="font-semibold text-forest">
              The Closest Yes — One change makes this work
            </p>
            <p className="text-sm font-medium text-charcoal">
              {alterations[0].title}
            </p>
            <p className="text-charcoal-muted">
              Sample cost: {formatInr(alterations[0].estimated_cost_inr)}
            </p>
          </div>
        )}

        {/* Reasons expand on demand */}
        {reasons.length > 0 && (
          <div className="stitch-line pt-2.5">
            <button
              type="button"
              aria-expanded={reasonsOpen}
              onClick={() => setReasonsOpen((prev) => !prev)}
              className="min-h-[36px] text-xs font-medium text-forest hover:underline cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest"
            >
              {reasonsOpen
                ? "Hide fit & dressing reasons"
                : `Why this matches (${reasons.length})`}
            </button>
            {reasonsOpen && (
              <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-charcoal-muted leading-relaxed">
                {reasons.map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
            )}
          </div>
        )}

        <div className="mt-auto pt-2">
          <Button
            type="button"
            size="md"
            variant={isSelected ? "primary" : "secondary"}
            disabled={!isSelected && atSelectionLimit}
            aria-pressed={isSelected}
            onClick={() => onToggleSelect(rankedItem.id)}
            className="min-h-[48px] w-full"
          >
            {isSelected
              ? "Selected for Compare"
              : atSelectionLimit
                ? "Max 3 Selected"
                : "Select to Compare"}
          </Button>
        </div>
      </div>
    </article>
  );
}

export default function DiscoverPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialRouteParam = searchParams.get("route") || "all";
  const selectedRoute = VALID_ROUTE_FILTERS.has(initialRouteParam)
    ? initialRouteParam
    : "all";

  const {
    journey,
    activeProfile,
    setSelectedIds,
    dismissInvalidationNotice,
  } = useJourney();

  const activeReference = journey.confirmedReference;
  const selectedIds = journey.selectedIds || [];
  const canContinue = selectedIds.length >= 1 && selectedIds.length <= 3;

  const [rankingResult, setRankingResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadTick, setReloadTick] = useState(0);
  const [showExcluded, setShowExcluded] = useState(false);

  const profilePayload = useMemo(
    () => toEvaluationProfilePayload(activeProfile),
    [activeProfile]
  );

  function handleRouteChange(nextRoute) {
    if (nextRoute === "all") {
      setSearchParams({});
    } else {
      setSearchParams({ route: nextRoute });
    }
  }

  function toggleCompareSelection(listingId) {
    setSelectedIds((prev) => {
      if (prev.includes(listingId)) {
        return prev.filter((id) => id !== listingId);
      }
      if (prev.length >= MAX_COMPARE_SELECTION) {
        return prev;
      }
      return [...prev, listingId];
    });
  }

  const loadAndRank = useCallback(
    async (routeValue, refObj, signal) => {
      setLoading(true);
      setError("");
      try {
        const params = routeValue === "all" ? {} : { route: routeValue };
        const rows = await fetchListings(params, signal);
        const list = Array.isArray(rows) ? rows : [];
        const candidates = list.map(toCandidateInput);

        if (
          refObj?.own_garment &&
          (routeValue === "all" || routeValue === "own")
        ) {
          candidates.unshift(refObj.own_garment);
        }

        if (candidates.length === 0) {
          setRankingResult({ recommendations: [], excluded: [] });
          return;
        }

        const ranked = await rankRecommendations(
          {
            profile: profilePayload,
            reference: refObj
              ? {
                  category: refObj.category || null,
                  colour: refObj.colour || null,
                  neckline_type: refObj.neckline_type || null,
                }
              : {},
            candidates,
            limit: 50,
          },
          signal
        );
        setRankingResult(ranked);
      } catch (err) {
        if (err.name === "AbortError") return;
        setError(
          err?.message || "Could not load garment matches right now."
        );
      } finally {
        setLoading(false);
      }
    },
    [profilePayload]
  );

  useEffect(() => {
    const controller = new AbortController();
    loadAndRank(selectedRoute, activeReference, controller.signal);
    return () => controller.abort();
  }, [selectedRoute, activeReference, reloadTick, loadAndRank]);

  const eligible = rankingResult?.recommendations || [];
  const excluded = rankingResult?.excluded || [];
  const totalCount = eligible.length + excluded.length;

  const selectedItems = useMemo(() => {
    const allItems = [...eligible, ...excluded];
    return selectedIds
      .map((id) => allItems.find((item) => item.id === id))
      .filter(Boolean);
  }, [eligible, excluded, selectedIds]);

  return (
    <div className="mx-auto max-w-7xl px-5 py-10 sm:px-8 sm:py-14 lg:px-10">
      <PageHeader
        eyebrow="Step 4 · Shop your matches"
        title="Recommendations across all four routes."
        description="Ranked by style similarity, dressing ease, size fit, and total budget. Pick up to 3 garments to compare side by side."
        statusLabel={
          journey.sampleMode ? "Sample Mode" : "Personalised Fit Check"
        }
      />

      {journey.invalidationNotice && (
        <Card padding="sm" className="mb-6 border-amber-300 bg-amber-50/80">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between text-sm text-amber-950">
            <p>{journey.invalidationNotice}</p>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={dismissInvalidationNotice}
            >
              Dismiss
            </Button>
          </div>
        </Card>
      )}

      {/* Compact reference bar + route filters */}
      <div className="mb-8 flex flex-col gap-4 rounded-2xl border border-sand bg-surface p-4 sm:p-5">
        {activeReference && (
          <div className="stitch-line-bottom pb-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="accent">Reference</Badge>
              {activeReference.is_sample && (
                <Badge tone="neutral">Sample Garment</Badge>
              )}
              <strong className="text-charcoal">{activeReference.name}</strong>
              <span className="text-xs text-charcoal-muted">
                · {formatLabel(activeReference.category)} ·{" "}
                {activeReference.colour || "any colour"}
              </span>
            </div>
            <Button to={ROUTES.confirm} variant="secondary" size="sm">
              Change garment
            </Button>
          </div>
        )}

        <div
          role="group"
          aria-label="Filter by route"
          className="flex flex-wrap items-center gap-2"
        >
          {ROUTE_FILTER_OPTIONS.map((opt) => {
            const active = selectedRoute === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                aria-pressed={active}
                onClick={() => handleRouteChange(opt.value)}
                className={`min-h-[44px] rounded-full border px-4 py-2 text-sm font-medium transition-colors cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest ${
                  active
                    ? "border-forest bg-forest text-ivory"
                    : "border-sand bg-ivory text-charcoal hover:border-forest hover:text-forest"
                }`}
              >
                {opt.label}
              </button>
            );
          })}
        </div>
      </div>

      {loading && (
        <LoadingState
          label="Finding your best matches..."
          description="Checking size fit, dressing ease, alterations, and budget for each garment."
        />
      )}

      {!loading && error && (
        <ErrorState
          title="Could not evaluate listings"
          message={error}
          onRetry={() => setReloadTick((n) => n + 1)}
        />
      )}

      {!loading && !error && totalCount === 0 && (
        <EmptyState
          badge="No Listings Found"
          title="No listings match right now"
          description="Adjust your profile, change your reference garment, or switch back to all routes."
          action={
            <div className="flex flex-wrap justify-center gap-3">
              <Button
                to={ROUTES.profile}
                variant="primary"
                size="lg"
                className="min-h-[48px]"
              >
                Edit profile
              </Button>
              <Button
                to={ROUTES.analyze}
                variant="secondary"
                size="lg"
                className="min-h-[48px]"
              >
                Change garment
              </Button>
              {selectedRoute !== "all" && (
                <Button
                  type="button"
                  variant="ghost"
                  size="lg"
                  onClick={() => handleRouteChange("all")}
                  className="min-h-[48px]"
                >
                  Show all routes
                </Button>
              )}
            </div>
          }
        />
      )}

      {!loading && !error && totalCount > 0 && (
        <div className="space-y-10">
          <section className="space-y-5">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h2 className="font-serif text-2xl font-normal text-charcoal">
                Matching garments ({eligible.length})
              </h2>
              <span className="text-xs text-charcoal-muted">
                Evaluated {totalCount} listing(s)
              </span>
            </div>

            {eligible.length === 0 ? (
              <EmptyState
                badge="No Matches"
                title="No garments matched this filter"
                description="Every evaluated garment in this route was excluded for tight fit, blocked dressing, or budget. Edit your profile or try another garment."
                action={
                  <div className="flex flex-wrap justify-center gap-3">
                    <Button
                      to={ROUTES.profile}
                      variant="primary"
                      size="lg"
                      className="min-h-[48px]"
                    >
                      Edit profile
                    </Button>
                    <Button
                      to={ROUTES.analyze}
                      variant="secondary"
                      size="lg"
                      className="min-h-[48px]"
                    >
                      Change garment
                    </Button>
                    {selectedRoute !== "all" && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="lg"
                        onClick={() => handleRouteChange("all")}
                        className="min-h-[48px]"
                      >
                        Show all routes
                      </Button>
                    )}
                  </div>
                }
              />
            ) : (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {eligible.map((rankedItem) => (
                  <ShopGarmentCard
                    key={rankedItem.id}
                    rankedItem={rankedItem}
                    isSelected={selectedIds.includes(rankedItem.id)}
                    atSelectionLimit={selectedIds.length >= MAX_COMPARE_SELECTION}
                    onToggleSelect={toggleCompareSelection}
                  />
                ))}
              </div>
            )}
          </section>

          {/* Collapsed excluded items section */}
          {excluded.length > 0 && (
            <section className="stitch-line pt-8 space-y-5">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h2 className="font-serif text-xl font-normal text-charcoal">
                    Excluded options ({excluded.length})
                  </h2>
                  <p className="mt-1 text-sm text-charcoal-muted">
                    Hidden from recommendations because of blocked dressing,
                    tight fit, or over-budget pricing.
                  </p>
                </div>
                <Button
                  type="button"
                  variant="secondary"
                  size="md"
                  aria-expanded={showExcluded}
                  onClick={() => setShowExcluded((prev) => !prev)}
                  className="min-h-[48px] shrink-0"
                >
                  {showExcluded
                    ? "Hide excluded options"
                    : `Show excluded options (${excluded.length})`}
                </Button>
              </div>

              {showExcluded && (
                <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
                  {excluded.map((rankedItem) => (
                    <div key={rankedItem.id} className="space-y-2">
                      <div className="rounded-xl border border-rose-200 bg-rose-50/80 p-3 text-xs text-rose-950">
                        <strong>Excluded:</strong>{" "}
                        {(rankedItem.exclusion_reasons || []).join(" ")}
                      </div>
                      <ShopGarmentCard
                        rankedItem={rankedItem}
                        isSelected={selectedIds.includes(rankedItem.id)}
                        atSelectionLimit={
                          selectedIds.length >= MAX_COMPARE_SELECTION
                        }
                        onToggleSelect={toggleCompareSelection}
                      />
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}
        </div>
      )}

      {/* Sticky comparison tray (up to 3 selections + Compare) */}
      <div
        role="region"
        aria-label="Compare tray"
        className="sticky bottom-3 z-30 mt-10 rounded-2xl border border-forest/35 bg-ivory/95 p-4 shadow-md backdrop-blur-sm"
      >
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-3">
            <Button
              to={ROUTES.profile}
              variant="secondary"
              size="md"
              className="min-h-[48px]"
            >
              Back
            </Button>

            <div className="flex flex-wrap items-center gap-2">
              {selectedItems.length === 0 ? (
                <p className="text-sm text-charcoal-muted">
                  Select 1 to 3 garments above to compare.
                </p>
              ) : (
                selectedItems.map((item) => (
                  <span
                    key={item.id}
                    className="inline-flex items-center gap-2 rounded-full border border-forest/30 bg-surface px-3 py-1.5 text-xs font-medium text-charcoal"
                  >
                    <span className="max-w-[140px] truncate">
                      {item.garment?.name || item.id}
                    </span>
                    <button
                      type="button"
                      aria-label={`Remove ${item.garment?.name || item.id} from compare`}
                      onClick={() => toggleCompareSelection(item.id)}
                      className="text-charcoal-muted hover:text-rose-700 cursor-pointer"
                    >
                      ×
                    </button>
                  </span>
                ))
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {selectedIds.length > 0 && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => setSelectedIds([])}
                className="min-h-[44px]"
              >
                Clear ({selectedIds.length}/{MAX_COMPARE_SELECTION})
              </Button>
            )}
            <Button
              type="button"
              size="lg"
              disabled={!canContinue}
              onClick={() => navigate(ROUTES.compare)}
              className="min-h-[48px] w-full sm:w-auto"
            >
              Compare ({selectedIds.length}/{MAX_COMPARE_SELECTION})
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
