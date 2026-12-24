import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import { TailorCard } from "../adaptation";
import {
  NECKLINE_OPTIONS,
  UPPER_BODY_CATEGORIES,
} from "../discovery/garmentOptions";
import {
  hasSavedProfile,
  loadProfileFromStorage,
  toEvaluationProfilePayload,
} from "../profile/profileStorage";
import {
  fetchListingById,
  rankRecommendations,
  resolveApiUrl,
  submitTryOn,
} from "../../services/api";

const MAX_COMPARE_OPTIONS = 3;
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

function OptionTryOnPanel({ item, hasAlterations, onClose }) {
  const [personFile, setPersonFile] = useState(null);
  const [garmentFile, setGarmentFile] = useState(null);
  const [consentChecked, setConsentChecked] = useState(false);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [showSamplePreview, setShowSamplePreview] = useState(false);

  async function handleRunTryOn(event) {
    event.preventDefault();
    setError("");
    if (!personFile || !garmentFile) {
      setError("Choose both a person photo and a garment photo (JPEG/PNG, max 4 MB).");
      return;
    }
    if (!ALLOWED_TYPES.includes(personFile.type) || !ALLOWED_TYPES.includes(garmentFile.type)) {
      setError("Only JPEG and PNG images are supported.");
      return;
    }
    if (personFile.size > MAX_IMAGE_BYTES || garmentFile.size > MAX_IMAGE_BYTES) {
      setError("Each image must be 4 MB or smaller.");
      return;
    }
    if (!consentChecked) {
      setError("Please confirm the photo shows a consenting adult.");
      return;
    }

    setRunning(true);
    try {
      const [person_image_base64, garment_image_base64] = await Promise.all([
        readFileAsBase64(personFile),
        readFileAsBase64(garmentFile),
      ]);
      const resp = await submitTryOn(
        {
          person_image_base64,
          person_mime_type: personFile.type,
          garment_image_base64,
          garment_mime_type: garmentFile.type,
          title: item.garment.name,
          consent_confirmed: true,
          adult_confirmation: true,
        },
        getVisitorId()
      );
      setResult(resp);
    } catch (err) {
      setError(err?.message || "Virtual try-on failed.");
    } finally {
      setRunning(false);
    }
  }

  return (
    <Card className="border-forest/30 bg-ivory/80 space-y-4" padding="sm">
      <div className="flex items-center justify-between gap-2">
        <h3 className="font-serif text-lg font-normal text-charcoal">
          Try-On: {item.garment.name}
        </h3>
        <Button type="button" variant="ghost" size="sm" onClick={onClose}>
          Close
        </Button>
      </div>

      {hasAlterations && (
        <p className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs font-medium text-amber-950">
          {ALTERATION_PREVIEW_NOTICE}
        </p>
      )}

      <form onSubmit={handleRunTryOn} className="space-y-3" noValidate>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="flex flex-col gap-1.5 text-xs font-medium text-charcoal">
            Person photo (JPEG/PNG)
            <input
              type="file"
              accept="image/jpeg,image/png"
              onChange={(e) => {
                setPersonFile(e.target.files?.[0] || null);
                setError("");
              }}
              className="min-h-[44px] rounded-lg border border-sand bg-surface p-2 text-xs"
            />
          </label>
          <label className="flex flex-col gap-1.5 text-xs font-medium text-charcoal">
            Garment photo (JPEG/PNG)
            <input
              type="file"
              accept="image/jpeg,image/png"
              onChange={(e) => {
                setGarmentFile(e.target.files?.[0] || null);
                setError("");
              }}
              className="min-h-[44px] rounded-lg border border-sand bg-surface p-2 text-xs"
            />
          </label>
        </div>

        <label className="flex min-h-[48px] cursor-pointer items-center gap-3 rounded-lg border border-sand bg-surface px-3 py-2 text-xs font-medium text-charcoal">
          <input
            type="checkbox"
            checked={consentChecked}
            onChange={(e) => {
              setConsentChecked(e.target.checked);
              setError("");
            }}
            className="h-5 w-5 shrink-0 accent-forest"
          />
          <span>I confirm this photo shows an adult who consents to virtual try-on.</span>
        </label>

        {error && (
          <p role="alert" className="text-xs text-rose-800 bg-rose-50 border border-rose-200 rounded-lg p-2.5">
            {error}
          </p>
        )}

        <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
          <Button
            type="submit"
            size="md"
            disabled={running || !consentChecked || !personFile || !garmentFile}
            className="min-h-[48px]"
          >
            {running ? "Generating Preview..." : "Generate Try-On Preview"}
          </Button>
          <Button
            type="button"
            size="md"
            variant="secondary"
            onClick={() => setShowSamplePreview(true)}
            className="min-h-[48px]"
          >
            View Saved Sample Preview (0 credits)
          </Button>
        </div>
      </form>

      {showSamplePreview && !result && (
        <figure className="space-y-2 text-center pt-2">
          <div className="flex flex-wrap justify-center gap-2">
            <Badge tone="neutral">Saved Sample Preview · No API Key Needed</Badge>
          </div>
          <img
            src="/samples/sample-tryon-preview.svg"
            alt={`Sample ${AI_PREVIEW_LABEL} of ${item.garment.name}`}
            className="mx-auto max-h-80 rounded-xl border border-sand object-contain"
          />
          <figcaption className="text-xs font-medium text-forest">
            Sample only — {AI_PREVIEW_LABEL}
          </figcaption>
        </figure>
      )}

      {result && result.status === "completed" && (
        <figure className="space-y-2 text-center pt-2">
          <div className="flex flex-wrap justify-center gap-2">
            {result.is_mock && <Badge tone="warning">Mock Preview</Badge>}
            {result.cached && <Badge tone="accent">Cached · 0 credits</Badge>}
          </div>
          <img
            src={resolveApiUrl(result.result_url)}
            alt={`${result.ai_label || AI_PREVIEW_LABEL} of ${item.garment.name}`}
            className="mx-auto max-h-80 rounded-xl border border-sand object-contain"
          />
          <figcaption className="text-xs font-medium text-forest">
            {result.ai_label || AI_PREVIEW_LABEL}
          </figcaption>
        </figure>
      )}

      {result && result.status === "failed" && (
        <p role="alert" className="text-xs text-rose-900 bg-rose-50 border border-rose-200 rounded-lg p-2.5">
          {result.error?.message || "Try-on could not be completed."}
        </p>
      )}
    </Card>
  );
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
  const [searchParams] = useSearchParams();
  const requestedIds = useMemo(() => {
    const raw = searchParams.get("ids") || "";
    return raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean)
      .slice(0, MAX_COMPARE_OPTIONS);
  }, [searchParams]);

  const [reference, setReference] = useState({
    category: "shirt",
    colour: "ivory",
    neckline_type: "collar",
  });
  const [rankingData, setRankingData] = useState(null);
  const [selectedIds, setSelectedIds] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [activeTailorId, setActiveTailorId] = useState(null);
  const [activeTryOnId, setActiveTryOnId] = useState(null);

  const profileExists = hasSavedProfile();
  const storedProfile = loadProfileFromStorage();

  const runRanking = useCallback(
    async (refInput, signal) => {
      setLoading(true);
      setError("");
      try {
        const profilePayload = toEvaluationProfilePayload(loadProfileFromStorage());
        let candidates = null;
        if (requestedIds.length > 0) {
          const fetched = await Promise.all(
            requestedIds.map((id) => fetchListingById(id, signal))
          );
          candidates = fetched.map(toCandidateInput);
        }

        const data = await rankRecommendations(
          {
            profile: profilePayload,
            reference: {
              category: refInput.category || null,
              colour: refInput.colour.trim() || null,
              neckline_type: refInput.neckline_type || null,
            },
            candidates,
            limit: 10,
          },
          signal
        );
        setRankingData(data);
        setSelectedIds(
          data.recommendations
            .slice(0, MAX_COMPARE_OPTIONS)
            .map((item) => item.id)
        );
        setActiveTailorId(null);
        setActiveTryOnId(null);
      } catch (err) {
        if (err.name === "AbortError") return;
        setError(err?.message || "Could not rank sample options.");
      } finally {
        setLoading(false);
      }
    },
    [requestedIds]
  );

  useEffect(() => {
    const controller = new AbortController();
    runRanking(reference, controller.signal);
    return () => controller.abort();
    // Initial ranking load on mount using default reference.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function toggleSelection(id) {
    setSelectedIds((prev) => {
      if (prev.includes(id)) return prev.filter((item) => item !== id);
      if (prev.length >= MAX_COMPARE_OPTIONS) return prev;
      return [...prev, id];
    });
  }

  const recommendations = rankingData?.recommendations || [];
  const excluded = rankingData?.excluded || [];
  const selectedItems = selectedIds
    .map((id) => recommendations.find((item) => item.id === id))
    .filter(Boolean);
  const activeTailorItem = selectedItems.find((i) => i.id === activeTailorId) ||
    recommendations.find((i) => i.id === activeTailorId) ||
    null;
  const activeTryOnItem = selectedItems.find((i) => i.id === activeTryOnId) || null;

  return (
    <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow="Comparison & Ranking"
        title="Compare your reference with up to 3 options."
        description="Blocked, tight, and over-budget options are excluded automatically (and listed below with reasons). Unknowns stay flagged. Try-on runs only when you click."
        statusLabel={
          rankingData?.using_sample_fixtures ? "Sample Fixtures" : "Ranked Results"
        }
        actions={
          <Button to={ROUTES.profile} variant="secondary" size="lg">
            {profileExists ? "Edit Profile" : "Set Up Profile"}
          </Button>
        }
      />

      {!profileExists && (
        <Card padding="sm" className="mb-8 border-amber-200 bg-amber-50/70">
          <p className="text-sm text-amber-950">
            No saved browser profile found. Options with missing measurements
            or budget are kept and flagged as <strong>unknown</strong>.{" "}
            <Link
              to={ROUTES.profile}
              className="font-medium underline underline-offset-2"
            >
              Add your profile
            </Link>{" "}
            for personalized filtering.
          </p>
        </Card>
      )}

      {/* Reference controls */}
      <Card className="mb-8 space-y-4">
        <h2 className="font-serif text-xl font-normal text-charcoal">
          Reference garment style
        </h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-4 sm:items-end">
          <label className="flex flex-col gap-1.5 text-sm font-medium text-charcoal">
            Category
            <select
              value={reference.category}
              onChange={(e) =>
                setReference((prev) => ({ ...prev, category: e.target.value }))
              }
              className="min-h-[48px] rounded-xl border border-sand bg-surface px-3 py-2.5 text-sm text-charcoal"
            >
              {UPPER_BODY_CATEGORIES.map((c) => (
                <option key={c.value} value={c.value}>
                  {c.label}
                </option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1.5 text-sm font-medium text-charcoal">
            Colour
            <input
              type="text"
              value={reference.colour}
              onChange={(e) =>
                setReference((prev) => ({ ...prev, colour: e.target.value }))
              }
              placeholder="e.g. ivory"
              className="min-h-[48px] rounded-xl border border-sand bg-surface px-3 py-2.5 text-sm text-charcoal"
            />
          </label>
          <label className="flex flex-col gap-1.5 text-sm font-medium text-charcoal">
            Neckline
            <select
              value={reference.neckline_type || ""}
              onChange={(e) =>
                setReference((prev) => ({
                  ...prev,
                  neckline_type: e.target.value || null,
                }))
              }
              className="min-h-[48px] rounded-xl border border-sand bg-surface px-3 py-2.5 text-sm text-charcoal"
            >
              {NECKLINE_OPTIONS.filter((n) => n.value !== null).map((n) => (
                <option key={n.value} value={n.value}>
                  {n.label}
                </option>
              ))}
            </select>
          </label>
          <Button
            type="button"
            size="lg"
            onClick={() => runRanking(reference)}
            disabled={loading}
            className="min-h-[48px] w-full"
          >
            {loading ? "Ranking..." : "Update Ranking"}
          </Button>
        </div>
      </Card>

      {error && (
        <div
          role="alert"
          className="mb-8 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
        >
          {error}
        </div>
      )}

      {/* Side-by-side grid: Reference + up to 3 selected options */}
      <section className="mb-10 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-serif text-2xl font-normal text-charcoal">
            Side-by-side comparison ({selectedItems.length}/{MAX_COMPARE_OPTIONS}{" "}
            options)
          </h2>
          <p className="text-xs text-charcoal-muted">
            {ALTERATION_PREVIEW_NOTICE}
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-4">
          {/* Reference Column */}
          <Card className="border-forest/40 bg-forest/5 space-y-3">
            <Badge tone="solid">Reference</Badge>
            <h3 className="font-serif text-xl font-normal text-charcoal">
              Your target style
            </h3>
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between gap-2">
                <dt className="text-charcoal-muted">Category</dt>
                <dd className="font-medium capitalize text-charcoal">
                  {formatLabel(reference.category)}
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-charcoal-muted">Colour</dt>
                <dd className="font-medium capitalize text-charcoal">
                  {reference.colour || "Any"}
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-charcoal-muted">Neckline</dt>
                <dd className="font-medium capitalize text-charcoal">
                  {formatLabel(reference.neckline_type)}
                </dd>
              </div>
            </dl>
            <p className="text-xs text-charcoal-muted pt-2">
              Options are ranked by style similarity (category, colour,
              neckline), then lowest total cost.
            </p>
          </Card>

          {/* Up to 3 Selected Options */}
          {selectedItems.map((item) => {
            const ev = item.evaluation;
            const hasAlts = (ev.suggested_alterations || []).length > 0;
            return (
              <Card key={item.id} className="flex flex-col gap-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge tone="neutral">{item.listing.channel}</Badge>
                  <span className="text-xs font-medium text-forest">
                    Style {Math.round(item.style_similarity_score * 100)}%
                  </span>
                </div>

                <div>
                  <h3 className="font-serif text-lg font-normal text-charcoal leading-snug">
                    {item.garment.name}
                  </h3>
                  <p className="text-xs text-charcoal-muted mt-0.5">
                    Size: {item.listing.size_label || "Not specified"} · Colour:{" "}
                    {item.garment.colour || "Unknown"}
                  </p>
                </div>

                {item.has_unknowns && (
                  <Badge tone="warning">
                    Flagged: {item.unknown_flags.map(formatLabel).join(", ")}
                  </Badge>
                )}

                <div className="grid grid-cols-3 gap-1.5 text-center">
                  <div className="rounded-lg bg-ivory p-2">
                    <p className="text-[10px] uppercase text-charcoal-muted">Size</p>
                    <Badge tone={statusTone(ev.size_status)} className="mt-1 px-2 py-0.5 text-[10px]">
                      {formatLabel(ev.size_status)}
                    </Badge>
                  </div>
                  <div className="rounded-lg bg-ivory p-2">
                    <p className="text-[10px] uppercase text-charcoal-muted">Dressing</p>
                    <Badge tone={statusTone(ev.dressing_status)} className="mt-1 px-2 py-0.5 text-[10px]">
                      {formatLabel(ev.dressing_status)}
                    </Badge>
                  </div>
                  <div className="rounded-lg bg-ivory p-2">
                    <p className="text-[10px] uppercase text-charcoal-muted">Budget</p>
                    <Badge tone={statusTone(ev.budget_status)} className="mt-1 px-2 py-0.5 text-[10px]">
                      {formatLabel(ev.budget_status)}
                    </Badge>
                  </div>
                </div>

                <div className="space-y-1 text-sm border-t border-sand/60 pt-2.5">
                  <div className="flex justify-between gap-2">
                    <span className="text-charcoal-muted">Total cost</span>
                    <strong className="text-charcoal">
                      {formatInr(ev.budget.total_cost_inr)}
                    </strong>
                  </div>
                  {Number(ev.budget.estimated_alteration_cost_inr) > 0 && (
                    <p className="text-xs text-charcoal-muted">
                      Includes {formatInr(ev.budget.estimated_alteration_cost_inr)}{" "}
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

                <div className="mt-auto flex flex-col gap-2 pt-2">
                  <Button
                    type="button"
                    size="md"
                    variant="secondary"
                    onClick={() => setActiveTryOnId(item.id)}
                    className="min-h-[48px] w-full"
                  >
                    Run Try-On (Optional)
                  </Button>
                  {hasAlts && (
                    <Button
                      type="button"
                      size="md"
                      onClick={() => setActiveTailorId(item.id)}
                      className="min-h-[48px] w-full"
                    >
                      View Tailor Card
                    </Button>
                  )}
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => toggleSelection(item.id)}
                    className="w-full"
                  >
                    Remove from Compare
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      </section>

      {/* Active Click-Triggered Try-On Panel */}
      {activeTryOnItem && (
        <div className="mb-10">
          <OptionTryOnPanel
            item={activeTryOnItem}
            hasAlterations={
              (activeTryOnItem.evaluation.suggested_alterations || []).length > 0
            }
            onClose={() => setActiveTryOnId(null)}
          />
        </div>
      )}

      {/* Active Tailor Card */}
      {activeTailorItem && (
        <div className="mb-10">
          <TailorCard
            item={activeTailorItem}
            implantedDevice={storedProfile.implanted_device}
            onClose={() => setActiveTailorId(null)}
          />
        </div>
      )}

      {/* All Ranked Recommendations Selector */}
      <section className="mb-10 space-y-4">
        <h2 className="font-serif text-2xl font-normal text-charcoal">
          Ranked options ({recommendations.length})
        </h2>
        {!loading && recommendations.length === 0 ? (
          <EmptyState
            badge="No Matching Options"
            title="All candidate options were excluded"
            description="Every option was blocked for dressing, tight in size, or over your budget. Adjust your profile measurements or budget, or review the excluded reasons below."
            action={
              <Button to={ROUTES.profile} variant="secondary">
                Adjust Profile
              </Button>
            }
          />
        ) : (
        <div className="space-y-3">
          {recommendations.map((item, index) => {
            const isSelected = selectedIds.includes(item.id);
            const atLimit = selectedIds.length >= MAX_COMPARE_OPTIONS && !isSelected;
            return (
              <Card
                key={item.id}
                padding="sm"
                className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-mono text-charcoal-muted">
                      #{index + 1}
                    </span>
                    <strong className="text-sm text-charcoal">
                      {item.garment.name}
                    </strong>
                    <Badge tone="neutral">{item.listing.channel}</Badge>
                    <Badge tone="accent">
                      Style {Math.round(item.style_similarity_score * 100)}%
                    </Badge>
                    {item.has_unknowns && (
                      <Badge tone="warning">
                        Unknown: {item.unknown_flags.map(formatLabel).join(", ")}
                      </Badge>
                    )}
                  </div>
                  <p className="text-xs text-charcoal-muted">
                    Total: {formatInr(item.total_cost_inr)} ·{" "}
                    {item.style_similarity_reasons.join(" ")}
                  </p>
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant={isSelected ? "secondary" : "primary"}
                  disabled={atLimit}
                  onClick={() => toggleSelection(item.id)}
                  className="min-h-[44px] shrink-0"
                >
                  {isSelected
                    ? "Selected"
                    : atLimit
                      ? "Max 3 selected"
                      : "Add to Compare"}
                </Button>
              </Card>
            );
          })}
        </div>
        )}
      </section>

      {/* Excluded options with reasons */}
      {excluded.length > 0 && (
        <section className="space-y-4">
          <div>
            <h2 className="font-serif text-2xl font-normal text-charcoal">
              Excluded options ({excluded.length})
            </h2>
            <p className="mt-1 text-sm text-charcoal-muted">
              Filtered out because dressing is blocked, size is tight, or total
              cost exceeds budget.
            </p>
          </div>
          <div className="space-y-3">
            {excluded.map((item) => (
              <Card
                key={item.id}
                padding="sm"
                className="border-rose-200/80 bg-rose-50/40 space-y-2"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <strong className="text-sm text-charcoal">
                    {item.garment.name}
                  </strong>
                  <Badge tone="neutral">{item.listing.channel}</Badge>
                  <Badge tone="danger">Excluded</Badge>
                </div>
                <ul className="list-disc pl-5 text-xs text-rose-950 space-y-1">
                  {item.exclusion_reasons.map((reason) => (
                    <li key={reason}>{reason}</li>
                  ))}
                </ul>
              </Card>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
