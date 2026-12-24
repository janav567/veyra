import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  Badge,
  Button,
  Card,
  OptionGroup,
  PageHeader,
  UploadIcon,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import { analyzeGarmentImage, evaluateGarment } from "../../services/api";
import {
  hasSavedProfile,
  loadProfileFromStorage,
  toEvaluationProfilePayload,
} from "../profile/profileStorage";
import { EvaluationResult } from "./EvaluationResult";
import {
  ALLOWED_IMAGE_TYPES,
  ALTERATIONS_ALLOWED_OPTIONS,
  CLOSURE_OPTIONS,
  CLOSURE_POSITION_OPTIONS,
  LISTING_CHANNEL_OPTIONS,
  MAX_IMAGE_BYTES,
  NECKLINE_OPTIONS,
  OPENING_OPTIONS,
  STRETCH_OPTIONS,
  UPPER_BODY_CATEGORIES,
} from "./garmentOptions";

const INITIAL_GARMENT_FORM = {
  name: "Upper-body garment",
  category: "shirt",
  opening_type: null,
  closure_type: null,
  closure_position: null,
  neckline_type: null,
  stretch: null,
  size_label: "",
  chest_cm: "",
  waist_cm: "",
  shoulder_cm: "",
};

const INITIAL_LISTING_FORM = {
  channel: "resale",
  price_inr: "",
  security_deposit_inr: "",
  rental_duration_days: "",
  alterations_allowed: null,
};

function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = String(reader.result || "");
      const idx = result.indexOf(",");
      resolve(idx >= 0 ? result.slice(idx + 1) : result);
    };
    reader.onerror = () => reject(new Error("Could not read selected file."));
    reader.readAsDataURL(file);
  });
}

function parsePositiveCmOrNull(raw) {
  if (raw === "" || raw === null || raw === undefined) return null;
  const num = Number(raw);
  if (!Number.isFinite(num) || num <= 0 || num > 300) return null;
  return num;
}

function parseMoneyOrNull(raw) {
  if (raw === "" || raw === null || raw === undefined) return null;
  const num = Number(raw);
  if (!Number.isFinite(num) || num < 0) return null;
  return num.toFixed(2);
}

function confidenceBadge(fieldName, fieldConfidence, analysisSource) {
  if (!analysisSource) return null;
  if (analysisSource === "manual_fallback") {
    return <Badge tone="neutral">Manual entry</Badge>;
  }
  const score = fieldConfidence?.[fieldName];
  if (score === null || score === undefined) {
    return <Badge tone="neutral">Not detected</Badge>;
  }
  const pct = Math.round(score * 100);
  if (score < 0.5) {
    return <Badge tone="warning">Low confidence ({pct}%)</Badge>;
  }
  return <Badge tone="accent">Detected ({pct}%)</Badge>;
}

export default function DiscoverPage() {
  const fileInputRef = useRef(null);

  const [step, setStep] = useState("upload"); // "upload" | "confirm" | "result"
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [uploadError, setUploadError] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  const [analysisMeta, setAnalysisMeta] = useState(null);
  const [garmentForm, setGarmentForm] = useState(INITIAL_GARMENT_FORM);
  const [listingForm, setListingForm] = useState(INITIAL_LISTING_FORM);
  const [userConfirmed, setUserConfirmed] = useState(false);

  const [evalError, setEvalError] = useState("");
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [evaluationResult, setEvaluationResult] = useState(null);

  const profileExists = hasSavedProfile();

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function handleFileChange(event) {
    const file = event.target.files?.[0];
    setUploadError("");
    if (!file) return;

    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
      setSelectedFile(null);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
      setUploadError("Please upload a JPEG or PNG image.");
      return;
    }

    if (file.size > MAX_IMAGE_BYTES) {
      setSelectedFile(null);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
      setUploadError("Image must be 4 MB or smaller.");
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  }

  function applyAnalysisToForm(analysis) {
    setAnalysisMeta({
      analysis_source: analysis.analysis_source,
      manual_entry_required: analysis.manual_entry_required,
      fallback_reason: analysis.fallback_reason,
      field_confidence: analysis.field_confidence || null,
      model_name: analysis.model_name || null,
    });
    setGarmentForm((prev) => ({
      ...prev,
      opening_type: analysis.opening_type ?? null,
      closure_type: analysis.closure_type ?? null,
      neckline_type: analysis.neckline_type ?? null,
      stretch: analysis.stretch ?? null,
      // Measurements are NEVER populated from the photo.
    }));
    setUserConfirmed(false);
    setEvalError("");
    setStep("confirm");
  }

  async function handleAnalyzePhoto() {
    if (!selectedFile) {
      setUploadError("Choose a JPEG or PNG photo first, or enter details manually.");
      return;
    }
    setUploadError("");
    setIsAnalyzing(true);
    try {
      const image_base64 = await readFileAsBase64(selectedFile);
      const analysis = await analyzeGarmentImage({
        image_base64,
        mime_type: selectedFile.type,
        filename: selectedFile.name,
      });
      applyAnalysisToForm(analysis);
    } catch (err) {
      // Fall back gracefully to manual entry if the analysis call fails.
      applyAnalysisToForm({
        analysis_source: "manual_fallback",
        manual_entry_required: true,
        fallback_reason:
          err?.message || "Photo analysis failed. Please enter garment details manually.",
        opening_type: null,
        closure_type: null,
        neckline_type: null,
        stretch: null,
        field_confidence: null,
      });
    } finally {
      setIsAnalyzing(false);
    }
  }

  function handleLoadSampleJourney() {
    setUploadError("");
    setSelectedFile(null);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    setAnalysisMeta({
      analysis_source: "sample",
      manual_entry_required: false,
      fallback_reason: null,
      field_confidence: {
        opening_type: 0.94,
        closure_type: 0.92,
        neckline_type: 0.9,
        stretch: 0.85,
      },
      model_name: "sample-fixture",
    });
    setGarmentForm({
      name: "Sample Pre-owned Ivory Cotton Shirt",
      category: "shirt",
      opening_type: "full_front",
      closure_type: "buttons",
      closure_position: "front",
      neckline_type: "collar",
      stretch: "none",
      size_label: "M",
      chest_cm: "106",
      waist_cm: "92",
      shoulder_cm: "44",
    });
    setListingForm({
      channel: "resale",
      price_inr: "1299",
      security_deposit_inr: "",
      rental_duration_days: "",
      alterations_allowed: true,
    });
    setUserConfirmed(false);
    setEvalError("");
    setStep("confirm");
  }

  function handleSkipToManual() {
    setUploadError("");
    applyAnalysisToForm({
      analysis_source: "manual_fallback",
      manual_entry_required: true,
      fallback_reason:
        "Manual entry selected. Fill in the garment details and measurements you know.",
      opening_type: null,
      closure_type: null,
      neckline_type: null,
      stretch: null,
      field_confidence: null,
    });
  }

  function updateGarmentField(key, value) {
    setGarmentForm((prev) => ({ ...prev, [key]: value }));
    setUserConfirmed(false);
    setEvalError("");
  }

  function updateListingField(key, value) {
    setListingForm((prev) => {
      const next = { ...prev, [key]: value };
      if (key === "channel" && value === "rental") {
        next.alterations_allowed = false;
      }
      return next;
    });
    setUserConfirmed(false);
    setEvalError("");
  }

  async function handleEvaluate(event) {
    event.preventDefault();
    if (!userConfirmed) {
      setEvalError("Please confirm the garment details before evaluating.");
      return;
    }

    for (const [key, label] of [
      ["chest_cm", "Garment chest (cm)"],
      ["waist_cm", "Garment waist (cm)"],
      ["shoulder_cm", "Garment shoulder (cm)"],
    ]) {
      const raw = garmentForm[key];
      if (raw !== "" && parsePositiveCmOrNull(raw) === null) {
        setEvalError(`${label} must be between 1 and 300 cm.`);
        return;
      }
    }
    if (
      listingForm.price_inr !== "" &&
      parseMoneyOrNull(listingForm.price_inr) === null
    ) {
      setEvalError("Price or rental fee must be 0 or greater.");
      return;
    }
    if (
      listingForm.channel === "rental" &&
      listingForm.security_deposit_inr !== "" &&
      parseMoneyOrNull(listingForm.security_deposit_inr) === null
    ) {
      setEvalError("Security deposit must be 0 or greater.");
      return;
    }
    if (
      listingForm.channel === "rental" &&
      listingForm.rental_duration_days !== ""
    ) {
      const days = Number(listingForm.rental_duration_days);
      if (!Number.isInteger(days) || days < 1 || days > 365) {
        setEvalError("Rental duration must be a whole number from 1 to 365 days.");
        return;
      }
    }

    setIsEvaluating(true);
    setEvalError("");
    try {
      const profile = toEvaluationProfilePayload(loadProfileFromStorage());
      const sizeLabel = garmentForm.size_label.trim() || "M";
      const gMeas = {
        chest_cm: parsePositiveCmOrNull(garmentForm.chest_cm),
        waist_cm: parsePositiveCmOrNull(garmentForm.waist_cm),
        shoulder_cm: parsePositiveCmOrNull(garmentForm.shoulder_cm),
      };
      const hasAnyGMeas = Object.values(gMeas).some((v) => v !== null);

      const garmentPayload = {
        name: garmentForm.name.trim() || "Upper-body garment",
        category: garmentForm.category,
        measurements_cm: hasAnyGMeas ? { [sizeLabel]: gMeas } : null,
        opening_type: garmentForm.opening_type,
        closure_type: garmentForm.closure_type,
        closure_position: garmentForm.closure_position,
        neckline_type: garmentForm.neckline_type,
        stretch: garmentForm.stretch,
        field_confidence: analysisMeta?.field_confidence || null,
        user_confirmed: true,
      };

      const isRental = listingForm.channel === "rental";
      const listingPayload = isRental
        ? {
            channel: "rental",
            route: "rental",
            rental_price_inr: parseMoneyOrNull(listingForm.price_inr),
            security_deposit_inr: parseMoneyOrNull(
              listingForm.security_deposit_inr
            ),
            rental_duration_days: listingForm.rental_duration_days
              ? Number(listingForm.rental_duration_days)
              : null,
            size_label: garmentForm.size_label.trim() || null,
            alterations_allowed: false,
          }
        : {
            channel: listingForm.channel,
            route: listingForm.channel === "resale" ? "preowned" : "new",
            purchase_price_inr: parseMoneyOrNull(listingForm.price_inr),
            size_label: garmentForm.size_label.trim() || null,
            alterations_allowed: listingForm.alterations_allowed,
          };

      const evaluation = await evaluateGarment({
        profile,
        garment: garmentPayload,
        listing: listingPayload,
      });
      setEvaluationResult(evaluation);
      setStep("result");
    } catch (err) {
      setEvalError(err?.message || "Could not evaluate this garment.");
    } finally {
      setIsEvaluating(false);
    }
  }

  function handleReset() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(null);
    setPreviewUrl(null);
    setUploadError("");
    setAnalysisMeta(null);
    setGarmentForm(INITIAL_GARMENT_FORM);
    setListingForm(INITIAL_LISTING_FORM);
    setUserConfirmed(false);
    setEvaluationResult(null);
    setEvalError("");
    setStep("upload");
  }

  return (
    <div className="mx-auto max-w-4xl px-5 py-12 sm:px-8 sm:py-16">
      <PageHeader
        eyebrow="Garment Check & Discovery"
        title="Upload, confirm, and evaluate."
        description="Upload a JPEG or PNG photo of an upper-body garment (max 4 MB) to detect opening, closure, neckline, and stretch. You always confirm details and enter measurements before running the J2 evaluation."
        actions={
          <Button to={ROUTES.profile} variant="secondary" size="lg">
            {profileExists ? "Edit Saved Profile" : "Set Up Profile"}
          </Button>
        }
      />

      {!profileExists && (
        <Card padding="sm" className="mb-8 border-amber-200 bg-amber-50/70">
          <p className="text-sm text-amber-950">
            No dressing profile is saved in this browser yet. You can still
            evaluate — missing profile fields will be shown as{" "}
            <strong>unknown</strong> — or{" "}
            <Link
              to={ROUTES.profile}
              className="font-medium underline underline-offset-2"
            >
              set up your profile
            </Link>{" "}
            first.
          </p>
        </Card>
      )}

      {/* Step Indicator */}
      <nav aria-label="Evaluation steps" className="mb-8">
        <ol className="grid grid-cols-3 gap-2 text-xs sm:text-sm">
          {[
            { id: "upload", label: "1. Photo or Manual" },
            { id: "confirm", label: "2. Confirm Details" },
            { id: "result", label: "3. Evaluation" },
          ].map((item) => {
            const active = step === item.id;
            return (
              <li
                key={item.id}
                aria-current={active ? "step" : undefined}
                className={`rounded-xl border px-3 py-3 text-center font-medium ${
                  active
                    ? "border-forest bg-forest text-ivory"
                    : "border-sand bg-surface text-charcoal-muted"
                }`}
              >
                {item.label}
              </li>
            );
          })}
        </ol>
      </nav>

      {/* STEP 1: UPLOAD */}
      {step === "upload" && (
        <Card className="space-y-6">
          <div className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-sand bg-ivory/60 px-6 py-10 text-center">
            <UploadIcon className="h-8 w-8 text-forest" />
            <h2 className="mt-4 font-serif text-2xl font-normal text-charcoal">
              Upload a garment photo
            </h2>
            <p className="mt-2 max-w-md text-sm text-charcoal-muted">
              JPEG or PNG only, maximum 4 MB. Measurements are never guessed
              from your photo.
            </p>

            <input
              ref={fileInputRef}
              id="garment-photo-input"
              type="file"
              accept="image/jpeg,image/png"
              onChange={handleFileChange}
              className="sr-only"
            />
            <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:justify-center">
              <Button
                type="button"
                size="lg"
                variant="secondary"
                onClick={() => fileInputRef.current?.click()}
                className="min-h-[52px]"
              >
                Choose JPEG / PNG Photo
              </Button>
              <Button
                type="button"
                size="lg"
                variant="primary"
                onClick={handleLoadSampleJourney}
                className="min-h-[52px]"
              >
                Load Sample Garment (No API Key)
              </Button>
              <Button
                type="button"
                size="lg"
                variant="ghost"
                onClick={handleSkipToManual}
                className="min-h-[52px]"
              >
                Enter Details Manually
              </Button>
            </div>

            {selectedFile && (
              <div className="mt-6 space-y-3">
                <p className="text-sm font-medium text-charcoal">
                  Selected: {selectedFile.name} (
                  {(selectedFile.size / 1024).toFixed(0)} KB)
                </p>
                {previewUrl && (
                  <img
                    src={previewUrl}
                    alt="Selected garment preview"
                    className="mx-auto max-h-64 rounded-xl border border-sand object-contain"
                  />
                )}
              </div>
            )}
          </div>

          {uploadError && (
            <p
              role="alert"
              className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-900"
            >
              {uploadError}
            </p>
          )}

          <div className="flex flex-col gap-3 sm:flex-row">
            <Button
              type="button"
              size="lg"
              onClick={handleAnalyzePhoto}
              disabled={!selectedFile || isAnalyzing}
              className="min-h-[52px] w-full sm:w-auto"
            >
              {isAnalyzing ? "Analyzing Photo..." : "Analyze Photo"}
            </Button>
          </div>
        </Card>
      )}

      {/* STEP 2: CONFIRMATION */}
      {step === "confirm" && (
        <form onSubmit={handleEvaluate} className="space-y-8" noValidate>
          {analysisMeta?.analysis_source === "sample" ? (
            <div
              role="status"
              className="rounded-2xl border border-forest/30 bg-forest/5 p-4 text-sm text-charcoal"
            >
              <p className="font-medium text-forest">
                Sample Journey — No API Key Used
              </p>
              <p className="mt-1 text-charcoal-muted">
                Loaded a saved sample pre-owned cotton shirt so you can test
                confirmation, J2 evaluation, comparison, and the tailor card
                without any API keys.
              </p>
            </div>
          ) : analysisMeta?.manual_entry_required ? (
            <div
              role="status"
              className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950"
            >
              <p className="font-medium">Manual entry mode</p>
              <p className="mt-1">{analysisMeta.fallback_reason}</p>
            </div>
          ) : (
            <div
              role="status"
              className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950"
            >
              <p className="font-medium">
                Photo analyzed — please review and confirm every field.
              </p>
              <p className="mt-1">
                Unsure fields are set to <strong>Unknown</strong>. Measurements
                are never guessed from the photo.
              </p>
            </div>
          )}

          {previewUrl && (
            <Card padding="sm" className="flex flex-col items-center gap-3 sm:flex-row">
              <img
                src={previewUrl}
                alt="Garment being confirmed"
                className="h-28 w-28 rounded-xl border border-sand object-cover"
              />
              <div className="text-sm text-charcoal-muted">
                <p className="font-medium text-charcoal">
                  {selectedFile?.name || "Uploaded garment"}
                </p>
                <p className="mt-1">
                  Check each construction option below against your photo or
                  garment label.
                </p>
              </div>
            </Card>
          )}

          <Card className="space-y-7">
            <div>
              <h2 className="font-serif text-2xl font-normal text-charcoal">
                Garment construction
              </h2>
              <p className="mt-1 text-sm text-charcoal-muted">
                Edit any detected value before confirming.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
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
                  value={garmentForm.name}
                  onChange={(e) => updateGarmentField("name", e.target.value)}
                  className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                />
              </div>

              <div className="flex flex-col gap-2">
                <label
                  htmlFor="garment-category"
                  className="text-sm font-medium text-charcoal"
                >
                  Upper-body category
                </label>
                <select
                  id="garment-category"
                  value={garmentForm.category}
                  onChange={(e) =>
                    updateGarmentField("category", e.target.value)
                  }
                  className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                >
                  {UPPER_BODY_CATEGORIES.map((cat) => (
                    <option key={cat.value} value={cat.value}>
                      {cat.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <OptionGroup
              legend="Opening type"
              name="opening_type"
              options={OPENING_OPTIONS}
              value={garmentForm.opening_type}
              onChange={(val) => updateGarmentField("opening_type", val)}
              columnsClass="grid-cols-2 sm:grid-cols-3"
              badge={confidenceBadge(
                "opening_type",
                analysisMeta?.field_confidence,
                analysisMeta?.analysis_source
              )}
            />

            <OptionGroup
              legend="Closure type"
              name="closure_type"
              options={CLOSURE_OPTIONS}
              value={garmentForm.closure_type}
              onChange={(val) => updateGarmentField("closure_type", val)}
              columnsClass="grid-cols-2 sm:grid-cols-3"
              badge={confidenceBadge(
                "closure_type",
                analysisMeta?.field_confidence,
                analysisMeta?.analysis_source
              )}
            />

            <OptionGroup
              legend="Closure position (optional)"
              name="closure_position"
              options={CLOSURE_POSITION_OPTIONS}
              value={garmentForm.closure_position}
              onChange={(val) => updateGarmentField("closure_position", val)}
              columnsClass="grid-cols-2 sm:grid-cols-3"
            />

            <OptionGroup
              legend="Neckline type"
              name="neckline_type"
              options={NECKLINE_OPTIONS}
              value={garmentForm.neckline_type}
              onChange={(val) => updateGarmentField("neckline_type", val)}
              columnsClass="grid-cols-2 sm:grid-cols-3"
              badge={confidenceBadge(
                "neckline_type",
                analysisMeta?.field_confidence,
                analysisMeta?.analysis_source
              )}
            />

            <OptionGroup
              legend="Fabric stretch"
              name="stretch"
              options={STRETCH_OPTIONS}
              value={garmentForm.stretch}
              onChange={(val) => updateGarmentField("stretch", val)}
              columnsClass="grid-cols-2 sm:grid-cols-5"
              badge={confidenceBadge(
                "stretch",
                analysisMeta?.field_confidence,
                analysisMeta?.analysis_source
              )}
            />
          </Card>

          <Card className="space-y-6">
            <div>
              <h2 className="font-serif text-2xl font-normal text-charcoal">
                Garment measurements (entered by you)
              </h2>
              <p className="mt-1 text-sm text-charcoal-muted">
                Optional. Never guessed from the photo. Leave blank if unknown.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
              <div className="flex flex-col gap-2">
                <label
                  htmlFor="garment-size-label"
                  className="text-sm font-medium text-charcoal"
                >
                  Size label (e.g. M, L)
                </label>
                <input
                  id="garment-size-label"
                  type="text"
                  placeholder="e.g. M"
                  value={garmentForm.size_label}
                  onChange={(e) =>
                    updateGarmentField("size_label", e.target.value)
                  }
                  className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                />
              </div>

              {[
                { key: "chest_cm", label: "Garment chest (cm)" },
                { key: "waist_cm", label: "Garment waist (cm)" },
                { key: "shoulder_cm", label: "Garment shoulder (cm)" },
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
                    value={garmentForm[field.key]}
                    onChange={(e) =>
                      updateGarmentField(field.key, e.target.value)
                    }
                    className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                  />
                </div>
              ))}
            </div>
          </Card>

          <Card className="space-y-6">
            <div>
              <h2 className="font-serif text-2xl font-normal text-charcoal">
                Listing &amp; price details
              </h2>
              <p className="mt-1 text-sm text-charcoal-muted">
                Used for alteration eligibility and budget checks.
              </p>
            </div>

            <OptionGroup
              legend="Listing channel"
              name="listing_channel"
              options={LISTING_CHANNEL_OPTIONS}
              value={listingForm.channel}
              onChange={(val) => updateListingField("channel", val)}
            />

            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
              <div className="flex flex-col gap-2">
                <label
                  htmlFor="listing-price"
                  className="text-sm font-medium text-charcoal"
                >
                  {listingForm.channel === "rental"
                    ? "Rental fee (INR)"
                    : "Purchase price (INR)"}
                </label>
                <input
                  id="listing-price"
                  type="number"
                  inputMode="decimal"
                  min="0"
                  step="10"
                  placeholder="Optional"
                  value={listingForm.price_inr}
                  onChange={(e) =>
                    updateListingField("price_inr", e.target.value)
                  }
                  className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                />
              </div>

              {listingForm.channel === "rental" && (
                <>
                  <div className="flex flex-col gap-2">
                    <label
                      htmlFor="listing-deposit"
                      className="text-sm font-medium text-charcoal"
                    >
                      Security deposit (INR, shown separately)
                    </label>
                    <input
                      id="listing-deposit"
                      type="number"
                      inputMode="decimal"
                      min="0"
                      step="10"
                      placeholder="Optional"
                      value={listingForm.security_deposit_inr}
                      onChange={(e) =>
                        updateListingField(
                          "security_deposit_inr",
                          e.target.value
                        )
                      }
                      className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                    />
                  </div>
                  <div className="flex flex-col gap-2">
                    <label
                      htmlFor="listing-duration"
                      className="text-sm font-medium text-charcoal"
                    >
                      Rental duration (days)
                    </label>
                    <input
                      id="listing-duration"
                      type="number"
                      inputMode="numeric"
                      min="1"
                      max="365"
                      placeholder="e.g. 4"
                      value={listingForm.rental_duration_days}
                      onChange={(e) =>
                        updateListingField(
                          "rental_duration_days",
                          e.target.value
                        )
                      }
                      className="min-h-[52px] rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                    />
                  </div>
                </>
              )}
            </div>

            <OptionGroup
              legend="Are alterations allowed?"
              description={
                listingForm.channel === "rental"
                  ? "Rentals can never be permanently altered."
                  : "Alterations are only suggested when explicitly allowed."
              }
              name="alterations_allowed"
              options={ALTERATIONS_ALLOWED_OPTIONS}
              value={
                listingForm.channel === "rental"
                  ? false
                  : listingForm.alterations_allowed
              }
              disabled={listingForm.channel === "rental"}
              onChange={(val) =>
                updateListingField("alterations_allowed", val)
              }
            />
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
                  setEvalError("");
                }}
                className="h-6 w-6 shrink-0 accent-forest"
              />
              <span className="text-sm sm:text-base font-medium text-charcoal">
                I have reviewed and confirmed these garment details (
                <code className="text-xs">user_confirmed</code>).
              </span>
            </label>
          </Card>

          {evalError && (
            <p
              role="alert"
              className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-900"
            >
              {evalError}
            </p>
          )}

          <div className="flex flex-col gap-3 sm:flex-row">
            <Button
              type="submit"
              size="lg"
              disabled={!userConfirmed || isEvaluating}
              className="min-h-[52px] w-full sm:w-auto"
            >
              {isEvaluating ? "Evaluating..." : "Evaluate Garment"}
            </Button>
            <Button
              type="button"
              size="lg"
              variant="secondary"
              onClick={() => setStep("upload")}
              className="min-h-[52px] w-full sm:w-auto"
            >
              Back to Upload
            </Button>
          </div>
        </form>
      )}

      {/* STEP 3: RESULT */}
      {step === "result" && evaluationResult && (
        <EvaluationResult
          result={evaluationResult}
          onEdit={() => setStep("confirm")}
          onReset={handleReset}
        />
      )}
    </div>
  );
}
