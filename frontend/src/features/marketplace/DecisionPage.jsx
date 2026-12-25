import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Badge, Button, Card, PageHeader } from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import { resolveListingImageUrl } from "../../services/api";
import { TailorCard } from "../adaptation";
import { useJourney } from "../journey/JourneyContext";

function formatLabel(value) {
  if (!value) return "Unknown";
  return value.replace(/_/g, " ");
}

function formatInr(value) {
  if (value === null || value === undefined) return "Not listed";
  return `INR ${Number(value).toFixed(2)}`;
}

function getRecommendedAction({ isOwn, isRental, hasAlts, route }) {
  if (isOwn) {
    return hasAlts
      ? "Adapt your garment using the Tailor Card below."
      : "Your garment already meets your fit and dressing checks.";
  }
  if (isRental) {
    return hasAlts
      ? "Rent for the occasion (demo). Note: alterations are not permitted on rentals."
      : "Rent for the occasion using the demo action below.";
  }
  if (hasAlts) {
    return `Buy ${route === "preowned" ? "pre-owned" : "new"} (demo), then follow the Tailor Card below.`;
  }
  return `Buy ${route === "preowned" ? "pre-owned" : "new"} (demo) — ready to wear.`;
}

export default function DecisionPage() {
  const navigate = useNavigate();
  const { journey, activeProfile, resetJourney } = useJourney();
  const [demoOutcome, setDemoOutcome] = useState("");

  const chosen = journey.finalChoice;
  if (!chosen) {
    return null;
  }

  const garment = chosen.garment || {};
  const listing = chosen.listing || {};
  const ev = chosen.evaluation || {};
  const isRental = listing.channel === "rental" || listing.route === "rental";
  const isOwn = chosen.id === "user-own-garment" || listing.route === "own";
  const hasAlts = (ev.suggested_alterations || []).length > 0;
  const imageUrl = resolveListingImageUrl(garment.images?.[0]);
  const recommendedAction = getRecommendedAction({
    isOwn,
    isRental,
    hasAlts,
    route: listing.route,
  });

  return (
    <div className="mx-auto max-w-5xl px-5 py-10 sm:px-8 sm:py-14">
      <PageHeader
        eyebrow="Step 6 · Final decision"
        title={garment.name || "Your chosen garment"}
        description="Review your final match, total cost, and next step. All buy and rent actions are simulated for this prototype."
        statusLabel={formatLabel(listing.route || listing.channel)}
      />

      <Card className="mb-8 space-y-6">
        <div className="grid grid-cols-1 gap-6 md:grid-cols-12 md:items-start">
          {imageUrl && (
            <div className="md:col-span-4 overflow-hidden rounded-xl border border-sand/80 bg-ivory">
              <img
                src={imageUrl}
                alt={garment.name || "Chosen garment"}
                className="aspect-[4/5] w-full object-contain p-3"
              />
            </div>
          )}

          <div className={`${imageUrl ? "md:col-span-8" : "md:col-span-12"} space-y-5`}>
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="accent">
                {formatLabel(listing.route || listing.channel)}
              </Badge>
              {isOwn && !listing.is_sample && (
                <Badge tone="solid">Your Own Garment</Badge>
              )}
              {listing.is_sample && <Badge tone="neutral">Sample Listing</Badge>}
              {journey.sampleMode && <Badge tone="warning">Sample Journey</Badge>}
            </div>

            <div className="rounded-xl border border-forest/30 bg-forest/5 p-4 text-sm">
              <p className="font-medium text-forest">Recommended action</p>
              <p className="mt-1 text-charcoal">{recommendedAction}</p>
            </div>

            <dl className="grid grid-cols-1 gap-3 text-sm sm:grid-cols-3">
              <div className="rounded-xl border border-sand bg-ivory p-3.5">
                <dt className="text-xs text-charcoal-muted">Size</dt>
                <dd className="mt-1 font-medium capitalize text-charcoal">
                  {formatLabel(ev.size_status)} ({listing.size_label || "N/A"})
                </dd>
              </div>
              <div className="rounded-xl border border-sand bg-ivory p-3.5">
                <dt className="text-xs text-charcoal-muted">Dressing</dt>
                <dd className="mt-1 font-medium capitalize text-charcoal">
                  {formatLabel(ev.dressing_status)}
                </dd>
              </div>
              <div className="rounded-xl border border-sand bg-ivory p-3.5">
                <dt className="text-xs text-charcoal-muted">Total cost</dt>
                <dd className="mt-1 font-semibold text-charcoal">
                  {formatInr(ev.budget?.total_cost_inr)}
                </dd>
              </div>
            </dl>

            {isRental &&
              ev.budget?.security_deposit_inr !== null &&
              ev.budget?.security_deposit_inr !== undefined && (
                <p className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-sm text-amber-950">
                  <strong>Refundable deposit (separate):</strong>{" "}
                  {formatInr(ev.budget.security_deposit_inr)}
                </p>
              )}

            {!isOwn && (
              <div className="stitch-line pt-4 space-y-3">
                <p className="text-xs text-charcoal-muted">
                  Demo only — no real payment or account is used.
                </p>
                <div className="flex flex-col gap-3 sm:flex-row">
                  <Button
                    type="button"
                    size="lg"
                    onClick={() => setDemoOutcome(isRental ? "rent" : "buy")}
                    className="min-h-[52px] w-full sm:w-auto"
                  >
                    {isRental ? "Rent (Demo)" : "Buy (Demo)"}
                  </Button>
                  <Button
                    type="button"
                    size="lg"
                    variant="secondary"
                    onClick={() => setDemoOutcome("reserve")}
                    className="min-h-[52px] w-full sm:w-auto"
                  >
                    Reserve (Demo)
                  </Button>
                </div>
              </div>
            )}

            {demoOutcome && (
              <div
                role="status"
                aria-live="polite"
                className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-medium text-emerald-950"
              >
                <strong>Demo confirmation:</strong>{" "}
                {demoOutcome === "buy"
                  ? "Simulated purchase recorded (demo only — no payment processed)."
                  : demoOutcome === "rent"
                    ? "Simulated rental recorded (demo only — no payment processed)."
                    : "Simulated reservation held for this session (demo only)."}
              </div>
            )}
          </div>
        </div>
      </Card>

      {hasAlts && (
        <div className="mb-8">
          <TailorCard
            item={chosen}
            implantedDevice={activeProfile?.implanted_device || "unknown"}
          />
        </div>
      )}

      <div className="stitch-line pt-6 flex flex-col gap-3 sm:flex-row">
        <Button
          to={ROUTES.compare}
          variant="secondary"
          size="lg"
          className="min-h-[52px] w-full sm:w-auto"
        >
          Back
        </Button>
        <Button
          type="button"
          size="lg"
          variant="ghost"
          onClick={() => {
            resetJourney();
            navigate(ROUTES.home);
          }}
          className="min-h-[52px] w-full sm:w-auto"
        >
          Start over
        </Button>
      </div>
    </div>
  );
}
