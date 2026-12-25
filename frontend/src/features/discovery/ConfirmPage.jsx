import { useState } from "react";
import { useNavigate } from "react-router-dom";
import shirtEditorial from "../../assets/shirt-editorial.svg";
import {
  Badge,
  Button,
  Card,
  OptionGroup,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import { useJourney } from "../journey/JourneyContext";
import {
  CLOSURE_OPTIONS,
  CLOSURE_POSITION_OPTIONS,
  NECKLINE_OPTIONS,
  OPENING_OPTIONS,
  STRETCH_OPTIONS,
  UPPER_BODY_CATEGORIES,
} from "./garmentOptions";

function parsePositiveCmOrNull(raw) {
  if (raw === "" || raw === null || raw === undefined) return null;
  const num = Number(raw);
  if (!Number.isFinite(num) || num <= 0 || num > 300) return null;
  return num;
}

function confidenceBadge(fieldName, fieldValue, fieldConfidence, source) {
  if (!source) return null;
  if (source === "sample") {
    return <Badge tone="neutral">Sample</Badge>;
  }
  if (source === "manual_fallback") {
    return <Badge tone="neutral">Manual entry</Badge>;
  }
  const score = fieldConfidence?.[fieldName];
  if (
    score === null ||
    score === undefined ||
    score < 0.6 ||
    fieldValue === null ||
    fieldValue === ""
  ) {
    return (
      <Badge swingTag tone="warning">
        Please check
      </Badge>
    );
  }
  const pct = Math.round(score * 100);
  return <Badge tone="accent">Detected ({pct}%)</Badge>;
}

export default function ConfirmPage() {
  const navigate = useNavigate();
  const { journey, setGarmentDraft, confirmReference, storageWarning } =
    useJourney();

  const draft = journey.garmentDraft;
  const [form, setForm] = useState(() => ({
    name: draft?.name || "Upper-body garment",
    category: draft?.category || "shirt",
    colour: draft?.colour || "",
    opening_type: draft?.opening_type ?? null,
    closure_type: draft?.closure_type ?? null,
    closure_position: draft?.closure_position ?? null,
    neckline_type: draft?.neckline_type ?? null,
    stretch: draft?.stretch ?? null,
    is_owned: Boolean(draft?.is_owned),
    size_label: draft?.size_label || "",
    chest_cm: draft?.chest_cm || "",
    waist_cm: draft?.waist_cm || "",
    shoulder_cm: draft?.shoulder_cm || "",
  }));

  const [userConfirmed, setUserConfirmed] = useState(() =>
    Boolean(journey.confirmedReference?.user_confirmed)
  );
  const [confirmError, setConfirmError] = useState("");

  function updateField(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
    setUserConfirmed(false);
    setConfirmError("");
  }

  function handleContinue(event) {
    event.preventDefault();
    if (!userConfirmed) {
      setConfirmError("Check the confirmation box to continue.");
      return;
    }

    if (form.is_owned) {
      for (const [key, label] of [
        ["chest_cm", "Garment chest (cm)"],
        ["waist_cm", "Garment waist (cm)"],
        ["shoulder_cm", "Garment shoulder (cm)"],
      ]) {
        const raw = form[key];
        if (raw !== "" && parsePositiveCmOrNull(raw) === null) {
          setConfirmError(`${label} must be between 1 and 300 cm.`);
          return;
        }
      }
    }

    const sizeLabel = form.size_label.trim() || "M";
    const gMeas = {
      chest_cm: parsePositiveCmOrNull(form.chest_cm),
      waist_cm: parsePositiveCmOrNull(form.waist_cm),
      shoulder_cm: parsePositiveCmOrNull(form.shoulder_cm),
    };
    const hasAnyGMeas = Object.values(gMeas).some((v) => v !== null);
    const cleanName = form.name.trim() || "Upper-body garment";

    const ownGarmentPayload = form.is_owned
      ? {
          id: "user-own-garment",
          garment: {
            name: cleanName,
            category: form.category,
            colour: form.colour.trim() || null,
            measurements_cm: hasAnyGMeas ? { [sizeLabel]: gMeas } : null,
            stretch: form.stretch,
            closure_type: form.closure_type,
            closure_position: form.closure_position,
            opening_type: form.opening_type,
            neckline_type: form.neckline_type,
            field_confidence: draft?.field_confidence || null,
            user_confirmed: true,
          },
          listing: {
            channel: "resale",
            route: "own",
            alterations_allowed: true,
            is_sample: false,
            purchase_price_inr: "0.00",
            size_label: form.size_label.trim() || null,
          },
        }
      : null;

    setGarmentDraft({
      ...draft,
      ...form,
    });

    confirmReference({
      name: cleanName,
      category: form.category,
      colour: form.colour.trim() || null,
      opening_type: form.opening_type,
      closure_type: form.closure_type,
      closure_position: form.closure_position,
      neckline_type: form.neckline_type,
      stretch: form.stretch,
      is_owned: form.is_owned,
      is_sample: draft?.source === "sample",
      own_garment: ownGarmentPayload,
      user_confirmed: true,
    });

    navigate(ROUTES.profile);
  }

  const previewImageSrc =
    draft?.image_data_url || (draft?.source === "sample" ? shirtEditorial : null);

  return (
    <div className="mx-auto max-w-6xl px-5 py-10 sm:px-8 sm:py-14">
      <PageHeader
        eyebrow="Step 2 · Review & confirm"
        title="Check the garment details."
        description="Edit anything that looks off. Any field marked 'Please check' was uncertain or unknown. Measurements are never guessed from photos."
        statusLabel={
          draft?.source === "sample"
            ? "Sample Garment"
            : draft?.manual_entry_required
              ? "Manual Entry"
              : "Photo Analyzed"
        }
      />

      {storageWarning && (
        <Card padding="sm" className="mb-6 border-amber-300 bg-amber-50/80">
          <p className="text-sm text-amber-950">{storageWarning}</p>
        </Card>
      )}

      {draft?.source === "sample" ? (
        <div
          role="status"
          className="mb-6 rounded-2xl border border-forest/30 bg-forest/5 p-4 text-sm text-charcoal"
        >
          <p className="font-medium text-forest">
            Sample Journey — Ready to Preview
          </p>
          <p className="mt-1 text-charcoal-muted">
            {journey.sampleMode
              ? "Using the labelled sample profile and sample garment (your saved profile is untouched)."
              : "Sample garment loaded. Review and confirm below to rank matches."}
          </p>
        </div>
      ) : draft?.manual_entry_required ? (
        <div
          role="status"
          className="mb-6 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950"
        >
          <p className="font-medium">Manual entry mode</p>
          <p className="mt-1">{draft.fallback_reason}</p>
        </div>
      ) : (
        <div
          role="status"
          className="mb-6 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950"
        >
          <p className="font-medium">
            Photo analyzed — please review and confirm every field.
          </p>
          <p className="mt-1">
            Uncertain fields are marked <strong>Please check</strong>.
            Measurements are never guessed from the photo.
          </p>
        </div>
      )}

      {/* Image beside editable attributes (stacked on mobile) */}
      <form
        onSubmit={handleContinue}
        className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start"
        noValidate
      >
        <aside className="lg:col-span-4 lg:sticky lg:top-24">
          <Card padding="sm" className="space-y-4">
            {previewImageSrc ? (
              <img
                src={previewImageSrc}
                alt={`Reference garment: ${form.name}`}
                className="aspect-[4/5] w-full rounded-xl border border-sand/70 bg-ivory object-cover"
              />
            ) : (
              <div className="flex aspect-[4/5] w-full items-center justify-center rounded-xl border border-dashed border-sand bg-ivory p-6 text-center text-sm text-charcoal-muted">
                No photo uploaded — using manual attributes.
              </div>
            )}
            <div className="stitch-line pt-3 text-sm">
              <p className="font-medium text-charcoal">
                {draft?.image_filename || form.name}
              </p>
              <p className="mt-1 text-xs text-charcoal-muted">
                Compare each attribute on the right against your garment.
              </p>
            </div>
          </Card>
        </aside>

        <div className="lg:col-span-8 space-y-8">
          <Card className="space-y-7">
            <div>
              <h2 className="font-serif text-2xl font-normal text-charcoal">
                Garment style &amp; construction
              </h2>
              <p className="mt-1 text-sm text-charcoal-muted">
                Changing any field recalculates Discover results and clears
                stale selections.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
              <div className="flex flex-col gap-2">
                <label
                  htmlFor="garment-name"
                  className="text-sm font-medium text-charcoal"
                >
                  Garment name
                </label>
                <input
                  id="garment-name"
                  type="text"
                  value={form.name}
                  onChange={(e) => updateField("name", e.target.value)}
                  className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                />
              </div>

              <div className="flex flex-col gap-2">
                <div className="flex items-center justify-between gap-2">
                  <label
                    htmlFor="garment-category"
                    className="text-sm font-medium text-charcoal"
                  >
                    Category
                  </label>
                  {confidenceBadge(
                    "category",
                    form.category,
                    draft?.field_confidence,
                    draft?.source
                  )}
                </div>
                <select
                  id="garment-category"
                  value={form.category}
                  onChange={(e) => updateField("category", e.target.value)}
                  className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                >
                  {UPPER_BODY_CATEGORIES.map((cat) => (
                    <option key={cat.value} value={cat.value}>
                      {cat.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex flex-col gap-2">
                <div className="flex items-center justify-between gap-2">
                  <label
                    htmlFor="garment-colour"
                    className="text-sm font-medium text-charcoal"
                  >
                    Colour
                  </label>
                  {confidenceBadge(
                    "colour",
                    form.colour,
                    draft?.field_confidence,
                    draft?.source
                  )}
                </div>
                <input
                  id="garment-colour"
                  type="text"
                  placeholder="e.g. ivory, sage, navy"
                  value={form.colour}
                  onChange={(e) => updateField("colour", e.target.value)}
                  className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                />
              </div>
            </div>

            <OptionGroup
              legend="Opening type"
              name="opening_type"
              options={OPENING_OPTIONS}
              value={form.opening_type}
              onChange={(val) => updateField("opening_type", val)}
              columnsClass="grid-cols-2 sm:grid-cols-3"
              badge={confidenceBadge(
                "opening_type",
                form.opening_type,
                draft?.field_confidence,
                draft?.source
              )}
            />

            <OptionGroup
              legend="Closure type"
              name="closure_type"
              options={CLOSURE_OPTIONS}
              value={form.closure_type}
              onChange={(val) => updateField("closure_type", val)}
              columnsClass="grid-cols-2 sm:grid-cols-3"
              badge={confidenceBadge(
                "closure_type",
                form.closure_type,
                draft?.field_confidence,
                draft?.source
              )}
            />

            <OptionGroup
              legend="Closure position (optional)"
              name="closure_position"
              options={CLOSURE_POSITION_OPTIONS}
              value={form.closure_position}
              onChange={(val) => updateField("closure_position", val)}
              columnsClass="grid-cols-2 sm:grid-cols-3"
            />

            <OptionGroup
              legend="Neckline type"
              name="neckline_type"
              options={NECKLINE_OPTIONS}
              value={form.neckline_type}
              onChange={(val) => updateField("neckline_type", val)}
              columnsClass="grid-cols-2 sm:grid-cols-3"
              badge={confidenceBadge(
                "neckline_type",
                form.neckline_type,
                draft?.field_confidence,
                draft?.source
              )}
            />

            <OptionGroup
              legend="Fabric stretch"
              name="stretch"
              options={STRETCH_OPTIONS}
              value={form.stretch}
              onChange={(val) => updateField("stretch", val)}
              columnsClass="grid-cols-2 sm:grid-cols-5"
              badge={confidenceBadge(
                "stretch",
                form.stretch,
                draft?.field_confidence,
                draft?.source
              )}
            />
          </Card>

          {/* Ownership option */}
          <Card className="space-y-5">
            <label
              htmlFor="is-owned-checkbox"
              className="flex min-h-[52px] cursor-pointer items-center gap-4 rounded-xl"
            >
              <input
                id="is-owned-checkbox"
                type="checkbox"
                checked={form.is_owned}
                onChange={(e) => updateField("is_owned", e.target.checked)}
                className="h-6 w-6 shrink-0 accent-forest"
              />
              <div>
                <span className="text-base font-medium text-charcoal">
                  I already own this garment (include in Adapt Existing)
                </span>
                <p className="text-xs text-charcoal-muted">
                  Evaluates this garment as your own wardrobe piece (INR 0 base
                  price, alterations allowed).
                </p>
              </div>
            </label>

            {form.is_owned && (
              <div className="stitch-line grid grid-cols-1 gap-5 pt-5 sm:grid-cols-2">
                <div className="flex flex-col gap-2">
                  <label
                    htmlFor="garment-size-label"
                    className="text-sm font-medium text-charcoal"
                  >
                    Size label (optional, e.g. M)
                  </label>
                  <input
                    id="garment-size-label"
                    type="text"
                    placeholder="e.g. M"
                    value={form.size_label}
                    onChange={(e) => updateField("size_label", e.target.value)}
                    className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                  />
                </div>

                {[
                  { key: "chest_cm", label: "Garment chest (cm, optional)" },
                  { key: "waist_cm", label: "Garment waist (cm, optional)" },
                  {
                    key: "shoulder_cm",
                    label: "Garment shoulder (cm, optional)",
                  },
                ].map((field) => (
                  <div key={field.key} className="flex flex-col gap-2">
                    <label
                      htmlFor={`garment-${field.key}`}
                      className="text-sm font-medium text-charcoal"
                    >
                      {field.label}
                    </label>
                    <input
                      id={`garment-${field.key}`}
                      type="number"
                      inputMode="decimal"
                      min="1"
                      max="300"
                      step="0.5"
                      placeholder="Unknown"
                      value={form[field.key]}
                      onChange={(e) => updateField(field.key, e.target.value)}
                      className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                    />
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card className="border-forest/30 bg-forest/5" padding="sm">
            <label
              htmlFor="user-confirmed-checkbox"
              className="flex min-h-[52px] cursor-pointer items-center gap-4 rounded-xl p-2"
            >
              <input
                id="user-confirmed-checkbox"
                type="checkbox"
                checked={userConfirmed}
                onChange={(e) => {
                  setUserConfirmed(e.target.checked);
                  setConfirmError("");
                }}
                className="h-6 w-6 shrink-0 accent-forest"
              />
              <span className="text-sm sm:text-base font-medium text-charcoal">
                I have reviewed and confirmed these garment details.
              </span>
            </label>
          </Card>

          {confirmError && (
            <p
              role="alert"
              className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-900"
            >
              {confirmError}
            </p>
          )}

          {!userConfirmed && (
            <p className="text-xs text-charcoal-muted">
              Continue disabled: check the confirmation box to continue.
            </p>
          )}

          <div className="flex flex-col gap-3 sm:flex-row">
            <Button
              to={ROUTES.analyze}
              variant="secondary"
              size="lg"
              className="min-h-[52px] w-full sm:w-auto"
            >
              Back
            </Button>
            <Button
              type="submit"
              size="lg"
              disabled={!userConfirmed}
              className="min-h-[52px] w-full sm:w-auto"
            >
              Continue
            </Button>
          </div>
        </div>
      </form>
    </div>
  );
}
