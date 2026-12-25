import { useState } from "react";
import { Badge, Button } from "../../components/ui";

const ALTERATION_PREVIEW_NOTICE =
  "Alteration preview shows the original garment; it is only valid if the change is hidden.";

function formatInr(value) {
  if (value === null || value === undefined) return "Not estimated";
  return `INR ${Number(value).toFixed(2)}`;
}

function buildTailorCardText({ item, implantedDevice }) {
  const garment = item.garment;
  const listing = item.listing;
  const evaluation = item.evaluation;
  const alterations = evaluation?.suggested_alterations || [];
  const reasons = (evaluation?.dressing?.checks || [])
    .filter((c) => c.status === "needs_change" || c.status === "blocked")
    .map((c) => `- ${c.reason}`);

  const totalSampleCost = alterations.reduce(
    (sum, alt) => sum + Number(alt.estimated_cost_inr || 0),
    0
  );

  const safetyLines = [
    implantedDevice === "no"
      ? "Implanted device status: no (confirm magnet comfort with wearer before stitching)."
      : `Implanted device status: ${implantedDevice || "unknown"} — do NOT use magnetic closures.`,
    "Confirm actual fabric weight, seam allowance, and wearer comfort before cutting or altering.",
    ALTERATION_PREVIEW_NOTICE,
  ];

  const modLines = alterations.map(
    (alt, idx) =>
      `${idx + 1}. ${alt.title} (${alt.difficulty.replace(/_/g, " ")}) — Sample cost: ${formatInr(alt.estimated_cost_inr)}\n   ${alt.description}`
  );

  return [
    "VEYRA — TAILOR CARD",
    "===================",
    `Garment: ${garment.name}`,
    `Size label: ${listing.size_label || "Not specified"}`,
    `Channel: ${listing.channel}`,
    "",
    "CHANGE NEEDED:",
    ...(modLines.length ? modLines : ["- No alteration specified."]),
    "",
    "REASON:",
    ...(reasons.length ? reasons : ["- Easier dressing access requested by wearer."]),
    "",
    `SAMPLE TOTAL COST: ${formatInr(totalSampleCost)} (estimate only — confirm with tailor)`,
    "",
    "SAFETY & REVIEW NOTE:",
    ...safetyLines.map((line) => `- ${line}`),
    "",
  ].join("\n");
}

export function TailorCard({ item, implantedDevice = "unknown", onClose }) {
  const [copyFeedback, setCopyFeedback] = useState("");
  const alterations = item?.evaluation?.suggested_alterations || [];
  const reasons = (item?.evaluation?.dressing?.checks || [])
    .filter((c) => c.status === "needs_change" || c.status === "blocked")
    .map((c) => c.reason);

  const totalSampleCost = alterations.reduce(
    (sum, alt) => sum + Number(alt.estimated_cost_inr || 0),
    0
  );

  const cardText = buildTailorCardText({ item, implantedDevice });
  const slug = (item.garment.name || "garment")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "")
    .slice(0, 48);

  async function handleCopy() {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(cardText);
        setCopyFeedback("Tailor card copied to clipboard.");
      } else {
        setCopyFeedback("Clipboard unavailable — please use Download (.txt).");
      }
    } catch {
      setCopyFeedback("Could not copy automatically — please use Download (.txt).");
    }
  }

  function handleDownload() {
    const blob = new Blob([cardText], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `tailor-card-${slug || "garment"}.txt`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    setCopyFeedback("Tailor card downloaded.");
  }

  return (
    <section
      aria-label="Tailor Card Pattern Sheet"
      className="rounded-2xl border-2 border-dashed border-forest/45 bg-ivory p-6 sm:p-8 space-y-6"
    >
      {/* Pattern sheet header */}
      <div className="stitch-line-bottom pb-5 flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge swingTag tone="accent">
              Tailor Pattern Sheet
            </Badge>
            <span className="text-xs text-charcoal-muted">
              Cut &amp; alteration guide
            </span>
          </div>
          <h3 className="mt-2.5 font-serif text-2xl sm:text-3xl font-normal text-charcoal">
            {item.garment.name}
          </h3>
        </div>
        {onClose && (
          <Button type="button" variant="ghost" size="sm" onClick={onClose}>
            Close
          </Button>
        )}
      </div>

      {/* Pattern spec strip */}
      <dl className="grid grid-cols-2 gap-4 sm:grid-cols-4 text-sm">
        <div>
          <dt className="text-xs text-charcoal-muted">Size label</dt>
          <dd className="mt-0.5 font-medium text-charcoal">
            {item.listing.size_label || "Not specified"}
          </dd>
        </div>
        <div>
          <dt className="text-xs text-charcoal-muted">Route</dt>
          <dd className="mt-0.5 font-medium capitalize text-charcoal">
            {(item.listing.route || item.listing.channel || "").replace(
              /_/g,
              " "
            )}
          </dd>
        </div>
        <div>
          <dt className="text-xs text-charcoal-muted">Changes</dt>
          <dd className="mt-0.5 font-medium text-charcoal">
            {alterations.length}
          </dd>
        </div>
        <div>
          <dt className="text-xs text-charcoal-muted">Sample total cost</dt>
          <dd className="mt-0.5 font-semibold text-forest">
            {formatInr(totalSampleCost)}
          </dd>
        </div>
      </dl>

      {/* Changes needed */}
      <div className="stitch-line pt-5 space-y-3">
        <h4 className="text-sm font-medium text-charcoal">
          Changes needed
        </h4>
        <ul className="space-y-2.5">
          {alterations.map((alt, idx) => (
            <li
              key={`${alt.title}-${idx}`}
              className="rounded-xl border border-sand bg-surface p-4 text-sm"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <strong className="text-charcoal">
                  {idx + 1}. {alt.title}
                </strong>
                <span className="font-medium text-forest">
                  {formatInr(alt.estimated_cost_inr)}
                </span>
              </div>
              <p className="mt-1 text-charcoal-muted">{alt.description}</p>
              <p className="mt-1 text-xs text-charcoal-muted">
                Difficulty: {alt.difficulty.replace(/_/g, " ")}
              </p>
            </li>
          ))}
        </ul>
      </div>

      {/* Reason */}
      <div className="stitch-line pt-5 space-y-2 text-sm">
        <h4 className="text-sm font-medium text-charcoal">Why this helps</h4>
        {reasons.length > 0 ? (
          <ul className="list-disc pl-5 text-charcoal-muted space-y-1">
            {reasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        ) : (
          <p className="text-charcoal-muted">
            Requested for easier dressing access.
          </p>
        )}
      </div>

      {/* Safety note */}
      <div className="rounded-xl border border-amber-300 bg-amber-50/90 p-4 text-sm text-amber-950 space-y-1.5">
        <p className="font-medium">Safety &amp; tailor check</p>
        <p>
          {implantedDevice === "no"
            ? "Implanted device status: no. Confirm seam allowance, fabric behaviour, and comfort with your tailor before altering."
            : `Implanted device status: ${implantedDevice || "unknown"} — do NOT use magnetic closures. Confirm seam allowance, fabric behaviour, and comfort with your tailor before altering.`}
        </p>
        <p className="text-xs font-medium">{ALTERATION_PREVIEW_NOTICE}</p>
      </div>

      {/* Copy and download */}
      <div className="stitch-line pt-5 flex flex-col gap-3 sm:flex-row sm:items-center">
        <Button
          type="button"
          size="lg"
          onClick={handleCopy}
          className="min-h-[48px] w-full sm:w-auto"
        >
          Copy Tailor Card
        </Button>
        <Button
          type="button"
          size="lg"
          variant="secondary"
          onClick={handleDownload}
          className="min-h-[48px] w-full sm:w-auto"
        >
          Download (.txt)
        </Button>
        {copyFeedback && (
          <span
            role="status"
            aria-live="polite"
            className="text-sm font-medium text-forest"
          >
            {copyFeedback}
          </span>
        )}
      </div>
    </section>
  );
}
