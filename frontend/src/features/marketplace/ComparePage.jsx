import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Badge,
  Button,
  Card,
  ErrorState,
  LoadingState,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import {
  fetchListingById,
  fetchTryOnConfig,
  rankRecommendations,
  resolveApiUrl,
  resolveListingImageUrl,
  submitTryOn,
} from "../../services/api";
import { useJourney } from "../journey/JourneyContext";
import { toEvaluationProfilePayload } from "../profile/profileStorage";

const MAX_IMAGE_BYTES = 4 * 1024 * 1024;
const ALLOWED_TYPES = ["image/jpeg", "image/png"];
const VISITOR_STORAGE_KEY = "veyra.visitorId.v1";
const AI_PREVIEW_LABEL = "AI-generated appearance preview, not a fit check";
const ALTERATION_PREVIEW_NOTICE =
  "Alteration preview shows the original garment; it is only valid if the change is hidden.";

function getVisitorId() {
  if (typeof window === "undefined" || !window.localStorage) {
    return "browser-anon";
  }
  const existing = window.localStorage.getItem(VISITOR_STORAGE_KEY);
  if (existing) return existing;
  const generated =
    window.crypto?.randomUUID?.() ||
    `visitor-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
  window.localStorage.setItem(VISITOR_STORAGE_KEY, generated);
  return generated;
}

function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = String(reader.result || "");
      const idx = result.indexOf(",");
      resolve(idx >= 0 ? result.slice(idx + 1) : result);
    };
    reader.onerror = () => reject(new Error("Could not read selected image."));
    reader.readAsDataURL(file);
  });
}

function isRasterRef(ref) {
  if (!ref || typeof ref !== "string") return false;
  const lower = ref.toLowerCase();
  return (
    lower.startsWith("sample-images/") &&
    (lower.endsWith(".jpg") || lower.endsWith(".jpeg") || lower.endsWith(".png"))
  );
}

function statusTone(status) {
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
  if (value === null || value === undefined) return "Unknown";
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

export default function ComparePage() {
  const navigate = useNavigate();
  const trackRef = useRef(null);
  const {
    journey,
    activeProfile,
    personPhoto,
    setPersonPhoto,
    setSelectedIds,
    setFinalChoice,
  } = useJourney();

  const selectedIds = journey.selectedIds || [];
  const activeRef = journey.confirmedReference;
  const finalChoice = journey.finalChoice;

  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadTick, setReloadTick] = useState(0);

  const [tryOnConfig, setTryOnConfig] = useState(null);
  const [tryOnGlobalError, setTryOnGlobalError] = useState("");
  const [tryOnStates, setTryOnStates] = useState({});
  const [garmentOverrides, setGarmentOverrides] = useState({});

  const canContinue = Boolean(
    finalChoice?.id && selectedIds.includes(finalChoice.id)
  );

  useEffect(() => {
    const controller = new AbortController();
    fetchTryOnConfig(getVisitorId(), controller.signal)
      .then(setTryOnConfig)
      .catch(() => {});
    return () => controller.abort();
  }, []);

  const loadShortlist = useCallback(
    async (signal) => {
      setLoading(true);
      setError("");
      try {
        const ownGarment = activeRef?.own_garment;
        const remoteIds = selectedIds.filter(
          (id) => !(id === "user-own-garment" && ownGarment)
        );
        const settled = await Promise.allSettled(
          remoteIds.map((id) => fetchListingById(id, signal))
        );
        const candidates = settled
          .filter((r) => r.status === "fulfilled")
          .map((r) => toCandidateInput(r.value));

        if (selectedIds.includes("user-own-garment") && ownGarment) {
          candidates.unshift(ownGarment);
        }

        if (candidates.length === 0) {
          throw new Error("Could not load selected options for comparison.");
        }

        const ranked = await rankRecommendations(
          {
            profile: toEvaluationProfilePayload(activeProfile),
            reference: activeRef
              ? {
                  category: activeRef.category || null,
                  colour: activeRef.colour || null,
                  neckline_type: activeRef.neckline_type || null,
                }
              : {},
            candidates,
            limit: 10,
          },
          signal
        );
        const allEvaluated = [
          ...(ranked.recommendations || []),
          ...(ranked.excluded || []),
        ];
        setItems(allEvaluated);
      } catch (err) {
        if (err.name === "AbortError") return;
        setError(err?.message || "Failed to load shortlisted garments.");
      } finally {
        setLoading(false);
      }
    },
    [selectedIds, activeRef, activeProfile]
  );

  useEffect(() => {
    const controller = new AbortController();
    loadShortlist(controller.signal);
    return () => controller.abort();
  }, [loadShortlist, reloadTick]);

  function handlePersonFileSelect(event) {
    const file = event.target.files?.[0] || null;
    setTryOnGlobalError("");
    if (!file) {
      setPersonPhoto((prev) => ({ ...prev, file: null }));
      return;
    }
    if (!ALLOWED_TYPES.includes(file.type)) {
      setPersonPhoto((prev) => ({ ...prev, file: null }));
      setTryOnGlobalError("Person photo must be a JPEG or PNG image.");
      return;
    }
    if (file.size > MAX_IMAGE_BYTES) {
      setPersonPhoto((prev) => ({ ...prev, file: null }));
      setTryOnGlobalError("Person photo must be 4 MB or smaller.");
      return;
    }
    setPersonPhoto((prev) => ({ ...prev, file }));
  }

  async function handleOneClickTryOn(item) {
    const itemId = item.id;
    const refImg = item.garment.images?.[0];
    const overrideFile = garmentOverrides[itemId] || null;
    const hasRasterRef = isRasterRef(refImg);

    if (!hasRasterRef && !overrideFile) {
      setTryOnStates((prev) => ({
        ...prev,
        [itemId]: {
          loading: false,
          error: "",
          showSamplePreview: true,
          result: null,
        },
      }));
      return;
    }

    if (!personPhoto.file) {
      setTryOnStates((prev) => ({
        ...prev,
        [itemId]: {
          loading: false,
          error:
            "Upload your consenting-adult photo in the optional Try-On bar above first.",
          showSamplePreview: false,
          result: null,
        },
      }));
      return;
    }
    if (!personPhoto.consent) {
      setTryOnStates((prev) => ({
        ...prev,
        [itemId]: {
          loading: false,
          error: "Please check the consenting-adult confirmation box above.",
          showSamplePreview: false,
          result: null,
        },
      }));
      return;
    }

    setTryOnStates((prev) => ({
      ...prev,
      [itemId]: {
        loading: true,
        error: "",
        showSamplePreview: false,
        result: null,
      },
    }));

    try {
      const person_image_base64 = await readFileAsBase64(personPhoto.file);
      const payload = {
        person_image_base64,
        person_mime_type: personPhoto.file.type,
        title: item.garment.name,
        consent_confirmed: true,
        adult_confirmation: true,
      };
      if (overrideFile) {
        payload.garment_image_base64 = await readFileAsBase64(overrideFile);
        payload.garment_mime_type = overrideFile.type;
      } else {
        payload.garment_image_ref = refImg;
      }

      const resp = await submitTryOn(payload, getVisitorId());
      setTryOnStates((prev) => ({
        ...prev,
        [itemId]: {
          loading: false,
          error:
            resp.status === "failed"
              ? resp.error?.message || "Try-on failed."
              : "",
          showSamplePreview: false,
          result: resp.status === "completed" ? resp : null,
        },
      }));
    } catch (err) {
      setTryOnStates((prev) => ({
        ...prev,
        [itemId]: {
          loading: false,
          error: err?.message || "Virtual try-on failed.",
          showSamplePreview: false,
          result: null,
        },
      }));
    }
  }

  function handleRemoveOption(itemId) {
    setSelectedIds((prev) => prev.filter((id) => id !== itemId));
  }

  function scrollCompareTrack(direction) {
    const el = trackRef.current;
    if (!el) return;
    const distance = Math.max(260, Math.round(el.clientWidth * 0.85));
    el.scrollBy({ left: direction * distance, behavior: "smooth" });
  }

  const desktopColsClass =
    items.length <= 1
      ? "md:grid-cols-1 max-w-md"
      : items.length === 2
        ? "md:grid-cols-2"
        : "md:grid-cols-3";

  return (
    <div className="mx-auto max-w-7xl px-5 py-10 sm:px-8 sm:py-14 lg:px-10">
      <PageHeader
        eyebrow="Step 5 · Compare & optional try-on"
        title="Compare your shortlisted options."
        description="Look at fit, dressing ease, total cost, and alterations side by side. Optionally preview try-on with one consented photo, or pick one directly."
        statusLabel={
          journey.sampleMode ? "Sample Mode" : `${selectedIds.length} Shortlisted`
        }
      />

      {/* Compact reference strip */}
      {activeRef && (
        <div className="mb-6 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-sand bg-surface px-4 py-3 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone="accent">Reference</Badge>
            <strong className="text-charcoal">{activeRef.name}</strong>
            <span className="text-xs text-charcoal-muted">
              · {formatLabel(activeRef.category)} ·{" "}
              {activeRef.colour || "any colour"} ·{" "}
              {formatLabel(activeRef.neckline_type)}
            </span>
          </div>
          <Button to={ROUTES.discover} variant="ghost" size="sm">
            Change shortlist
          </Button>
        </div>
      )}

      {/* Optional Virtual Try-On Bar (person photo stays in memory only) */}
      <Card className="mb-8 border-forest/30 bg-ivory/80 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="font-serif text-xl font-normal text-charcoal">
              Optional Virtual Try-On (Not required to choose)
            </h2>
            <p className="text-xs text-charcoal-muted mt-0.5">
              {AI_PREVIEW_LABEL}. {ALTERATION_PREVIEW_NOTICE}
            </p>
          </div>
          {tryOnConfig?.mock_mode && (
            <Badge tone="warning">Sample Preview Mode · 0 Credits</Badge>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 sm:items-center">
          <label className="flex flex-col gap-1.5 text-xs font-medium text-charcoal">
            Your photo (JPEG or PNG, max 4 MB — stays in memory only)
            <input
              type="file"
              accept="image/jpeg,image/png"
              onChange={handlePersonFileSelect}
              className="min-h-[48px] rounded-xl border border-sand bg-surface p-2.5 text-xs"
            />
          </label>

          <label className="flex min-h-[52px] cursor-pointer items-center gap-3 rounded-xl border border-sand bg-surface px-4 py-2.5 text-xs font-medium text-charcoal">
            <input
              type="checkbox"
              checked={personPhoto.consent}
              onChange={(e) => {
                setPersonPhoto((prev) => ({
                  ...prev,
                  consent: e.target.checked,
                }));
                setTryOnGlobalError("");
              }}
              className="h-5 w-5 shrink-0 accent-forest"
            />
            <span>
              I confirm this photo shows an adult who consents to virtual
              try-on.
            </span>
          </label>
        </div>

        {personPhoto.file && (
          <p className="text-xs text-forest font-medium">
            Photo ready in memory: {personPhoto.file.name}
          </p>
        )}

        {tryOnGlobalError && (
          <p
            role="alert"
            className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-900"
          >
            {tryOnGlobalError}
          </p>
        )}
      </Card>

      {loading && (
        <LoadingState
          label="Loading shortlisted garments..."
          description="Preparing side-by-side comparison."
        />
      )}

      {!loading && error && (
        <ErrorState
          title="Could not load shortlisted garments"
          message={error}
          onRetry={() => setReloadTick((n) => n + 1)}
        />
      )}

      {!loading && !error && (
        <section className="space-y-4">
          {/* Mobile carousel navigation buttons */}
          {items.length > 1 && (
            <div className="flex items-center justify-between gap-2 md:hidden">
              <span className="text-xs text-charcoal-muted">
                Swipe or use buttons to compare ({items.length})
              </span>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={() => scrollCompareTrack(-1)}
                  className="min-h-[40px]"
                >
                  Previous
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={() => scrollCompareTrack(1)}
                  className="min-h-[40px]"
                >
                  Next
                </Button>
              </div>
            </div>
          )}

          {/* Side-by-side large images (swipeable on mobile, grid on md+) */}
          <div
            ref={trackRef}
            className={`flex snap-x snap-mandatory gap-5 overflow-x-auto pb-3 md:grid md:overflow-visible md:pb-0 ${desktopColsClass}`}
          >
            {items.map((item) => {
              const ev = item.evaluation;
              const hasAlts = (ev.suggested_alterations || []).length > 0;
              const isChosen = finalChoice?.id === item.id;
              const isOwn =
                item.id === "user-own-garment" ||
                item.listing.route === "own";
              const imageUrl = resolveListingImageUrl(item.garment.images?.[0]);
              const tryState = tryOnStates[item.id];

              return (
                <article
                  key={item.id}
                  className={`flex w-[86vw] max-w-sm shrink-0 snap-center flex-col overflow-hidden rounded-2xl border bg-surface md:w-auto md:max-w-none md:shrink ${
                    isChosen
                      ? "border-forest ring-2 ring-forest/30"
                      : "border-sand"
                  }`}
                >
                  {/* Large garment image */}
                  <div className="relative aspect-[4/5] w-full border-b border-sand/60 bg-ivory overflow-hidden">
                    {imageUrl ? (
                      <img
                        src={imageUrl}
                        alt={item.garment.name}
                        className="h-full w-full object-contain p-4"
                      />
                    ) : (
                      <div className="flex h-full w-full items-center justify-center p-6 text-center text-xs text-charcoal-muted">
                        No garment photo
                      </div>
                    )}
                    <div className="absolute top-3 left-3 flex flex-wrap gap-1.5">
                      <Badge tone="neutral">
                        {formatLabel(
                          item.listing.route || item.listing.channel
                        )}
                      </Badge>
                      {isOwn && !item.listing.is_sample && (
                        <Badge tone="solid">Your Own</Badge>
                      )}
                    </div>
                  </div>

                  <div className="flex flex-1 flex-col gap-4 p-5">
                    <div>
                      <div className="flex items-baseline justify-between gap-2">
                        <h3 className="font-serif text-xl font-normal text-charcoal leading-snug">
                          {item.garment.name}
                        </h3>
                        <span className="text-xs font-medium text-forest shrink-0">
                          Style {Math.round(item.style_similarity_score * 100)}%
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-charcoal-muted">
                        Size: {item.listing.size_label || "Not specified"} ·
                        Colour: {item.garment.colour || "Unknown"}
                      </p>
                    </div>

                    <div className="flex flex-wrap gap-1.5">
                      <Badge swingTag tone={statusTone(ev.size_status)}>
                        Size: {formatLabel(ev.size_status)}
                      </Badge>
                      <Badge swingTag tone={statusTone(ev.dressing_status)}>
                        Dressing: {formatLabel(ev.dressing_status)}
                      </Badge>
                      <Badge swingTag tone={statusTone(ev.budget_status)}>
                        Budget: {formatLabel(ev.budget_status)}
                      </Badge>
                    </div>

                    <div className="stitch-line pt-3 space-y-1 text-sm">
                      <div className="flex justify-between gap-2">
                        <span className="text-charcoal-muted">Total cost</span>
                        <strong className="text-charcoal">
                          {formatInr(ev.budget.total_cost_inr)}
                        </strong>
                      </div>
                      {Number(ev.budget.estimated_alteration_cost_inr) > 0 && (
                        <p className="text-xs text-charcoal-muted">
                          Includes{" "}
                          {formatInr(ev.budget.estimated_alteration_cost_inr)}{" "}
                          sample alteration.
                        </p>
                      )}
                      {ev.budget.security_deposit_inr !== null &&
                        ev.budget.security_deposit_inr !== undefined && (
                          <p className="text-xs text-amber-900">
                            Deposit (separate):{" "}
                            {formatInr(ev.budget.security_deposit_inr)}
                          </p>
                        )}
                    </div>

                    {hasAlts && (
                      <p className="rounded-lg border border-amber-200 bg-amber-50/70 p-2.5 text-xs text-amber-950">
                        {ALTERATION_PREVIEW_NOTICE}
                      </p>
                    )}

                    {tryState?.result && (
                      <figure className="space-y-1.5 rounded-xl border border-sand bg-ivory p-2.5 text-center">
                        <div className="flex flex-wrap justify-center gap-1.5">
                          {tryState.result.is_mock && (
                            <Badge tone="warning">Mock Preview</Badge>
                          )}
                          {tryState.result.cached && (
                            <Badge tone="accent">Cached · 0 credits</Badge>
                          )}
                        </div>
                        <img
                          src={resolveApiUrl(tryState.result.result_url)}
                          alt={`${AI_PREVIEW_LABEL} of ${item.garment.name}`}
                          className="mx-auto max-h-60 rounded-lg object-contain"
                        />
                        <figcaption className="text-[11px] font-medium text-forest">
                          {tryState.result.ai_label || AI_PREVIEW_LABEL}
                        </figcaption>
                      </figure>
                    )}

                    {tryState?.showSamplePreview && !tryState?.result && (
                      <figure className="space-y-2 rounded-xl border border-sand bg-ivory p-2.5 text-center">
                        <Badge tone="neutral">
                          Saved Sample Preview · 0 Credits
                        </Badge>
                        <img
                          src="/samples/sample-tryon-preview.svg"
                          alt={`Sample ${AI_PREVIEW_LABEL} of ${item.garment.name}`}
                          className="mx-auto max-h-60 rounded-lg object-contain"
                        />
                        <figcaption className="text-[11px] font-medium text-forest">
                          Sample only — {AI_PREVIEW_LABEL}
                        </figcaption>
                        <label className="block text-left text-[11px] text-charcoal-muted pt-1">
                          Or upload a JPEG/PNG garment photo for Clothsy:
                          <input
                            type="file"
                            accept="image/jpeg,image/png"
                            onChange={(e) => {
                              const f = e.target.files?.[0] || null;
                              setGarmentOverrides((prev) => ({
                                ...prev,
                                [item.id]: f,
                              }));
                            }}
                            className="mt-1 block w-full text-[11px]"
                          />
                        </label>
                      </figure>
                    )}

                    {tryState?.error && (
                      <p
                        role="alert"
                        className="rounded-lg border border-rose-200 bg-rose-50 p-2 text-xs text-rose-900"
                      >
                        {tryState.error}
                      </p>
                    )}

                    <div className="mt-auto flex flex-col gap-2 pt-2">
                      <Button
                        type="button"
                        size="md"
                        variant="secondary"
                        disabled={tryState?.loading}
                        onClick={() => handleOneClickTryOn(item)}
                        className="min-h-[48px] w-full"
                      >
                        {tryState?.loading
                          ? "Generating Preview..."
                          : isRasterRef(item.garment.images?.[0]) ||
                              garmentOverrides[item.id]
                            ? "Try On (Optional)"
                            : "Preview Try-On (0 Credits)"}
                      </Button>

                      <Button
                        type="button"
                        size="md"
                        variant={isChosen ? "primary" : "secondary"}
                        aria-pressed={isChosen}
                        onClick={() => setFinalChoice(item)}
                        className="min-h-[48px] w-full"
                      >
                        {isChosen ? "Chosen" : "Choose this one"}
                      </Button>

                      <Button
                        type="button"
                        size="sm"
                        variant="ghost"
                        onClick={() => handleRemoveOption(item.id)}
                        className="w-full"
                      >
                        Remove
                      </Button>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </section>
      )}

      {/* Stage Navigation: Back + Continue */}
      <div className="stitch-line mt-10 pt-6 space-y-3">
        {!canContinue && (
          <p className="text-xs text-charcoal-muted">
            Continue disabled: select &ldquo;Choose this one&rdquo; on an
            option above (try-on is optional).
          </p>
        )}
        <div className="flex flex-col gap-3 sm:flex-row">
          <Button
            to={ROUTES.discover}
            variant="secondary"
            size="lg"
            className="min-h-[52px] w-full sm:w-auto"
          >
            Back
          </Button>
          <Button
            type="button"
            size="lg"
            disabled={!canContinue}
            onClick={() => navigate(ROUTES.decision)}
            className="min-h-[52px] w-full sm:w-auto"
          >
            Continue
          </Button>
        </div>
      </div>
    </div>
  );
}
