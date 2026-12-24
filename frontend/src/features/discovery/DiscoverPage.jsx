import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  LoadingState,
  OptionGroup,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import {
  evaluateGarment,
  fetchListings,
  resolveListingImageUrl,
} from "../../services/api";
import {
  hasSavedProfile,
  loadProfileFromStorage,
  toEvaluationProfilePayload,
} from "../profile/profileStorage";

const MAX_COMPARE_SELECTION = 3;
const VALID_ROUTE_FILTERS = new Set(["all", "own", "preowned", "rental", "new"]);

const ROUTE_FILTER_OPTIONS = [
  { value: "all", label: "All routes" },
  { value: "own", label: "Own" },
  { value: "preowned", label: "Pre-owned" },
  { value: "rental", label: "Rental" },
  { value: "new", label: "New" },
];

const ROUTE_BADGE_LABELS = {
  own: "Own",
  preowned: "Pre-owned",
  rental: "Rental",
  new: "New",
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

function toEvaluationRequestPayload(listingRow, profilePayload) {
  const g = listingRow.garment || {};
  return {
    profile: profilePayload,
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

function getExclusionReasons(evaluation) {
  const reasons = [];
  if (evaluation.dressing_status === "blocked") {
    const blocked = (evaluation.dressing?.checks || [])
      .filter((c) => c.status === "blocked")
      .map((c) => c.reason);
    reasons.push(blocked[0] || "Dressing is blocked for your profile.");
  }
  if (evaluation.size_status === "tight") {
    const tight = (evaluation.size?.dimensions || [])
      .filter((d) => d.status === "tight")
      .map((d) => d.reason);
    reasons.push(tight[0] || "Garment ease is tight.");
  }
  if (evaluation.budget_status === "over") {
    reasons.push(
      evaluation.budget?.reasons?.[0] || "Total cost exceeds your budget."
    );
  }
  return reasons;
}

function ListingResultCard({
  item,
  evaluation,
  isSelected,
  atSelectionLimit,
  onToggleSelect,
  demoAction,
  onDemoAction,
}) {
  const garment = item.garment || {};
  const imageUrl = resolveListingImageUrl(garment.images?.[0]);
  const isRental = item.channel === "rental" || item.route === "rental";
  const isOwn = item.route === "own";
  const priceValue = isRental ? item.rental_price_inr : item.purchase_price_inr;

  return (
    <Card
      className={`flex flex-col gap-4 ${
        isSelected ? "border-forest ring-1 ring-forest/30" : ""
      }`}
    >
      {imageUrl && (
        <div className="overflow-hidden rounded-xl border border-sand/80 bg-ivory">
          <img
            src={imageUrl}
            alt={garment.name || "Sample garment"}
            className="h-48 w-full object-contain p-2"
            loading="lazy"
          />
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="accent">
            {ROUTE_BADGE_LABELS[item.route] ||
              formatLabel(item.route || item.channel)}
          </Badge>
          {item.is_sample && <Badge tone="neutral">Sample Listing</Badge>}
        </div>
        <Badge tone="solid">Live Evaluation</Badge>
      </div>

      <div>
        <h3 className="font-serif text-xl font-normal text-charcoal leading-snug">
          {garment.name}
        </h3>
        <p className="mt-1 text-xs text-charcoal-muted">
          Category: {formatLabel(garment.category)} · Size:{" "}
          {item.size_label || "Not specified"}
        </p>
      </div>

      <div className="rounded-xl border border-sand/70 bg-ivory/60 p-3 text-sm space-y-1">
        <div className="flex items-center justify-between gap-2">
          <span className="text-charcoal-muted">
            {isRental ? "Rental fee" : "Price"}
          </span>
          <strong className="text-charcoal">{formatInr(priceValue)}</strong>
        </div>
        {Number(evaluation.budget?.estimated_alteration_cost_inr) > 0 && (
          <div className="flex items-center justify-between gap-2 text-xs text-charcoal-muted">
            <span>Sample alterations</span>
            <span>
              {formatInr(evaluation.budget.estimated_alteration_cost_inr)}
            </span>
          </div>
        )}
        {isRental &&
          item.security_deposit_inr !== null &&
          item.security_deposit_inr !== undefined && (
            <div className="flex items-center justify-between gap-2 text-xs text-amber-900">
              <span>Deposit (separate)</span>
              <strong>{formatInr(item.security_deposit_inr)}</strong>
            </div>
          )}
      </div>

      <div className="grid grid-cols-3 gap-2 text-center">
        <div className="rounded-lg border border-sand/60 bg-ivory p-2">
          <p className="text-[10px] uppercase tracking-wider text-charcoal-muted">
            Size
          </p>
          <Badge
            tone={verdictTone(evaluation.size_status)}
            className="mt-1 px-2 py-0.5 text-[10px]"
          >
            {formatLabel(evaluation.size_status)}
          </Badge>
        </div>
        <div className="rounded-lg border border-sand/60 bg-ivory p-2">
          <p className="text-[10px] uppercase tracking-wider text-charcoal-muted">
            Dressing
          </p>
          <Badge
            tone={verdictTone(evaluation.dressing_status)}
            className="mt-1 px-2 py-0.5 text-[10px]"
          >
            {formatLabel(evaluation.dressing_status)}
          </Badge>
        </div>
        <div className="rounded-lg border border-sand/60 bg-ivory p-2">
          <p className="text-[10px] uppercase tracking-wider text-charcoal-muted">
            Budget
          </p>
          <Badge
            tone={verdictTone(evaluation.budget_status)}
            className="mt-1 px-2 py-0.5 text-[10px]"
          >
            {formatLabel(evaluation.budget_status)}
          </Badge>
        </div>
      </div>

      <ul className="list-disc space-y-1 pl-5 text-xs text-charcoal-muted leading-relaxed">
        {(evaluation.reasons || []).slice(0, 5).map((reason) => (
          <li key={reason}>{reason}</li>
        ))}
      </ul>

      <div className="mt-auto space-y-2 pt-2">
        <Button
          type="button"
          size="md"
          variant={isSelected ? "primary" : "secondary"}
          disabled={!isSelected && atSelectionLimit}
          aria-pressed={isSelected}
          onClick={() => onToggleSelect(item.id)}
          className="min-h-[48px] w-full"
        >
          {isSelected
            ? "Selected for Compare"
            : atSelectionLimit
              ? "Max 3 Selected"
              : "Select for Compare"}
        </Button>

        {!isOwn && (
          <div className="grid grid-cols-2 gap-2">
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() =>
                onDemoAction(item.id, isRental ? "rent" : "buy")
              }
              className="min-h-[44px] w-full"
            >
              {isRental ? "Simulate Rent (Demo)" : "Simulate Buy (Demo)"}
            </Button>
            <Button
              type="button"
              size="sm"
              variant="ghost"
              onClick={() => onDemoAction(item.id, "reserve")}
              className="min-h-[44px] w-full border border-sand"
            >
              Simulate Reserve (Demo)
            </Button>
          </div>
        )}

        {demoAction && (
          <p
            role="status"
            aria-live="polite"
            className="rounded-lg border border-forest/30 bg-forest/5 px-3 py-2 text-xs text-forest"
          >
            <strong>Demo only:</strong>{" "}
            {demoAction === "buy"
              ? "Simulated purchase recorded (no payment or account used)."
              : demoAction === "rent"
                ? "Simulated rental recorded (no payment or account used)."
                : "Simulated reservation held for this session (no payment or account used)."}
          </p>
        )}
      </div>
    </Card>
  );
}

export default function DiscoverPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialRouteParam = searchParams.get("route") || "all";
  const selectedRoute = VALID_ROUTE_FILTERS.has(initialRouteParam)
    ? initialRouteParam
    : "all";

  const [evaluatedItems, setEvaluatedItems] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [demoActions, setDemoActions] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadTick, setReloadTick] = useState(0);

  function handleRouteChange(nextRoute) {
    if (nextRoute === "all") {
      setSearchParams({});
    } else {
      setSearchParams({ route: nextRoute });
    }
  }

  function handleDemoAction(listingId, actionType) {
    setDemoActions((prev) => ({ ...prev, [listingId]: actionType }));
  }

  const profileExists = hasSavedProfile();
  const profilePayload = useMemo(
    () => toEvaluationProfilePayload(loadProfileFromStorage()),
    []
  );

  const loadAndEvaluate = useCallback(
    async (routeValue, signal) => {
      setLoading(true);
      setError("");
      try {
        const params = routeValue === "all" ? {} : { route: routeValue };
        const rows = await fetchListings(params, signal);
        const list = Array.isArray(rows) ? rows : [];

        const results = await Promise.all(
          list.map(async (item) => {
            const evaluation = await evaluateGarment(
              toEvaluationRequestPayload(item, profilePayload),
              signal
            );
            return {
              item,
              evaluation,
              exclusionReasons: getExclusionReasons(evaluation),
            };
          })
        );
        setEvaluatedItems(results);
      } catch (err) {
        if (err.name === "AbortError") return;
        setError(
          err?.message || "Could not load and evaluate listings from backend."
        );
      } finally {
        setLoading(false);
      }
    },
    [profilePayload]
  );

  useEffect(() => {
    const controller = new AbortController();
    loadAndEvaluate(selectedRoute, controller.signal);
    return () => controller.abort();
  }, [selectedRoute, reloadTick, loadAndEvaluate]);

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

  const eligible = evaluatedItems.filter(
    (entry) => entry.exclusionReasons.length === 0
  );
  const excluded = evaluatedItems.filter(
    (entry) => entry.exclusionReasons.length > 0
  );

  const compareHref =
    selectedIds.length > 0
      ? `${ROUTES.compare}?ids=${encodeURIComponent(selectedIds.join(","))}`
      : ROUTES.compare;

  return (
    <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow="Results Board · All Four Routes"
        title="Discover garments evaluated for your profile."
        description="Real listings evaluated by the deterministic J2 service using your browser-only profile (never stored in the database). Select up to 3 options to compare side by side."
        statusLabel="Real Listings · Live J2 Evaluation"
        actions={
          <>
            <Button to={ROUTES.profile} variant="secondary" size="lg">
              {profileExists ? "Edit Profile" : "Set Up Profile"}
            </Button>
            <Button to={compareHref} size="lg">
              {selectedIds.length > 0
                ? `Compare Selected (${selectedIds.length}/${MAX_COMPARE_SELECTION})`
                : "Open Compare"}
            </Button>
          </>
        }
      />

      {!profileExists && (
        <Card padding="sm" className="mb-8 border-amber-300 bg-amber-50/80">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="text-sm text-amber-950">
              <p className="font-medium">
                No dressing profile saved in this browser yet
              </p>
              <p className="mt-1">
                Evaluations currently treat missing measurements, dressing
                needs, and budget as <strong>unknown</strong> (with{" "}
                <code>implanted_device = unknown</code>). Your profile stays in{" "}
                <code>localStorage</code> only.
              </p>
            </div>
            <Button
              to={ROUTES.profile}
              size="md"
              className="min-h-[48px] shrink-0"
            >
              Create Browser Profile
            </Button>
          </div>
        </Card>
      )}

      {/* Route Filter Controls */}
      <Card className="mb-8 space-y-4">
        <OptionGroup
          legend="Filter by route"
          name="discover_route_filter"
          options={ROUTE_FILTER_OPTIONS}
          value={selectedRoute}
          onChange={handleRouteChange}
          columnsClass="grid-cols-2 sm:grid-cols-5"
        />
        {selectedIds.length > 0 && (
          <div className="flex flex-col gap-3 border-t border-sand/70 pt-4 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm text-charcoal">
              <strong>{selectedIds.length}</strong> of{" "}
              {MAX_COMPARE_SELECTION} options selected for comparison.
            </p>
            <div className="flex flex-wrap gap-2">
              <Button to={compareHref} size="md" className="min-h-[48px]">
                Compare Selected ({selectedIds.length})
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="md"
                onClick={() => setSelectedIds([])}
                className="min-h-[48px]"
              >
                Clear Selection
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Loading State */}
      {loading && (
        <LoadingState
          label="Evaluating listings across routes..."
          description="Fetching real listings and running deterministic size, dressing, alteration, and budget checks."
        />
      )}

      {/* Error State */}
      {!loading && error && (
        <ErrorState
          title="Could not evaluate listings"
          message={error}
          onRetry={() => setReloadTick((n) => n + 1)}
        />
      )}

      {/* Empty State */}
      {!loading && !error && evaluatedItems.length === 0 && (
        <EmptyState
          badge="No Listings Found"
          title="No listings match this route yet"
          description="Seed the database with sample garments (`python -m app.database.seed`) or switch back to All routes."
          action={
            selectedRoute !== "all" ? (
              <Button
                type="button"
                size="lg"
                onClick={() => handleRouteChange("all")}
                className="min-h-[48px]"
              >
                Show All Routes
              </Button>
            ) : (
              <Button to={ROUTES.compare} variant="secondary" size="lg">
                Open Compare
              </Button>
            )
          }
        />
      )}

      {/* Eligible Results Board */}
      {!loading && !error && evaluatedItems.length > 0 && (
        <div className="space-y-12">
          <section className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-serif text-2xl font-normal text-charcoal">
                Matching options ({eligible.length})
              </h2>
              <span className="text-xs text-charcoal-muted">
                Evaluated {evaluatedItems.length} listing(s)
              </span>
            </div>

            {eligible.length === 0 ? (
              <EmptyState
                badge="All Filtered Out"
                title="Every listing in this route was excluded"
                description="Review the excluded options below, select All routes, or update your profile measurements and budget."
                action={
                  <div className="flex flex-wrap justify-center gap-3">
                    {selectedRoute !== "all" && (
                      <Button
                        type="button"
                        size="lg"
                        onClick={() => handleRouteChange("all")}
                        className="min-h-[48px]"
                      >
                        Show All Routes
                      </Button>
                    )}
                    <Button
                      to={ROUTES.profile}
                      variant="secondary"
                      size="lg"
                      className="min-h-[48px]"
                    >
                      Edit Profile
                    </Button>
                  </div>
                }
              />
            ) : (
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
                {eligible.map(({ item, evaluation }) => (
                  <ListingResultCard
                    key={item.id}
                    item={item}
                    evaluation={evaluation}
                    isSelected={selectedIds.includes(item.id)}
                    atSelectionLimit={selectedIds.length >= MAX_COMPARE_SELECTION}
                    onToggleSelect={toggleCompareSelection}
                    demoAction={demoActions[item.id]}
                    onDemoAction={handleDemoAction}
                  />
                ))}
              </div>
            )}
          </section>

          {/* Excluded Options Section */}
          {excluded.length > 0 && (
            <section className="space-y-5 border-t border-sand/80 pt-10">
              <div>
                <h2 className="font-serif text-2xl font-normal text-charcoal">
                  Excluded options ({excluded.length})
                </h2>
                <p className="mt-1 text-sm text-charcoal-muted">
                  Separated because J2 evaluation flagged blocked dressing, tight
                  size, or over-budget pricing.
                </p>
              </div>

              <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
                {excluded.map(({ item, evaluation, exclusionReasons }) => (
                  <div key={item.id} className="space-y-2">
                    <div className="rounded-xl border border-rose-200 bg-rose-50/70 p-3 text-xs text-rose-950">
                      <strong className="uppercase tracking-wider">
                        Excluded why:
                      </strong>{" "}
                      {exclusionReasons.join(" ")}
                    </div>
                    <ListingResultCard
                      item={item}
                      evaluation={evaluation}
                      isSelected={selectedIds.includes(item.id)}
                      atSelectionLimit={
                        selectedIds.length >= MAX_COMPARE_SELECTION
                      }
                      onToggleSelect={toggleCompareSelection}
                      demoAction={demoActions[item.id]}
                      onDemoAction={handleDemoAction}
                    />
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
