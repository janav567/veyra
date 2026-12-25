import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import jacketEditorial from "../../assets/jacket-editorial.svg";
import kurtaEditorial from "../../assets/kurta-editorial.svg";
import shirtEditorial from "../../assets/shirt-editorial.svg";
import {
  Badge,
  Button,
  Card,
  PageHeader,
  UploadIcon,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import { analyzeGarmentImage } from "../../services/api";
import { useJourney } from "../journey/JourneyContext";
import { SAMPLE_GARMENT_DRAFT } from "../journey/journeyStore";
import { ALLOWED_IMAGE_TYPES, MAX_IMAGE_BYTES } from "./garmentOptions";

const SAMPLE_GALLERY = [
  {
    id: "sample-shirt",
    title: "Classic Cotton Shirt",
    subtitle: "Front button placket · Woven",
    image: shirtEditorial,
    alt: "Sample illustration of a classic cotton button-down shirt",
    draft: SAMPLE_GARMENT_DRAFT,
  },
  {
    id: "sample-kurta",
    title: "Sage Linen Kurta",
    subtitle: "Pullover · Round neck · Slight stretch",
    image: kurtaEditorial,
    alt: "Sample illustration of a sage linen kurta",
    draft: {
      ...SAMPLE_GARMENT_DRAFT,
      name: "Sample Sage Linen Kurta",
      category: "kurta",
      colour: "sage",
      opening_type: "pullover",
      closure_type: "none",
      neckline_type: "round",
      stretch: "low",
    },
  },
  {
    id: "sample-jacket",
    title: "Structured Work Jacket",
    subtitle: "Front zipper · Woven · No stretch",
    image: jacketEditorial,
    alt: "Sample illustration of a structured front-zip jacket",
    draft: {
      ...SAMPLE_GARMENT_DRAFT,
      name: "Sample Structured Work Jacket",
      category: "jacket",
      colour: "forest",
      opening_type: "front",
      closure_type: "zipper",
      neckline_type: "collared",
      stretch: "none",
    },
  },
];

function readFileAsDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("Could not read selected file."));
    reader.readAsDataURL(file);
  });
}

export default function AnalyzePage() {
  const navigate = useNavigate();
  const fileInputRef = useRef(null);
  const { journey, setGarmentDraft, storageWarning } = useJourney();

  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadError, setUploadError] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isDragging, setIsDragging] = useState(false);

  const existingDraft = journey.garmentDraft;
  const previewSrc = existingDraft?.image_data_url || null;
  const canContinue = Boolean(existingDraft);

  async function processFile(file) {
    setUploadError("");
    if (!file) return;

    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
      setSelectedFile(null);
      setUploadError("Please choose a JPEG or PNG image.");
      return;
    }

    if (file.size > MAX_IMAGE_BYTES) {
      setSelectedFile(null);
      setUploadError("Image must be 4 MB or smaller.");
      return;
    }

    try {
      const dataUrl = await readFileAsDataUrl(file);
      setSelectedFile({ file, dataUrl });
    } catch (err) {
      setUploadError(err?.message || "Could not read selected file.");
    }
  }

  async function handleFileChange(event) {
    await processFile(event.target.files?.[0]);
  }

  async function handleDrop(event) {
    event.preventDefault();
    setIsDragging(false);
    await processFile(event.dataTransfer?.files?.[0]);
  }

  async function handleAnalyzePhoto() {
    if (!selectedFile) {
      setUploadError(
        "Choose a JPEG or PNG photo first, pick a sample below, or enter details manually."
      );
      return;
    }
    setUploadError("");
    setIsAnalyzing(true);
    try {
      const commaIdx = selectedFile.dataUrl.indexOf(",");
      const base64 =
        commaIdx >= 0
          ? selectedFile.dataUrl.slice(commaIdx + 1)
          : selectedFile.dataUrl;

      const analysis = await analyzeGarmentImage({
        image_base64: base64,
        mime_type: selectedFile.file.type,
        filename: selectedFile.file.name,
      });

      setGarmentDraft({
        source: analysis.analysis_source || "gemini",
        name: "Analyzed upper-body garment",
        category: analysis.category ?? "shirt",
        colour: analysis.colour ?? "",
        opening_type: analysis.opening_type ?? null,
        closure_type: analysis.closure_type ?? null,
        closure_position: null,
        neckline_type: analysis.neckline_type ?? null,
        stretch: analysis.stretch ?? null,
        is_owned: false,
        size_label: "",
        chest_cm: "",
        waist_cm: "",
        shoulder_cm: "",
        field_confidence: analysis.field_confidence || null,
        manual_entry_required: Boolean(analysis.manual_entry_required),
        fallback_reason: analysis.fallback_reason || null,
        image_data_url: selectedFile.dataUrl,
        image_filename: selectedFile.file.name,
      });
      navigate(ROUTES.confirm);
    } catch (err) {
      setGarmentDraft({
        source: "manual_fallback",
        name: "Upper-body garment",
        category: "shirt",
        colour: "",
        opening_type: null,
        closure_type: null,
        closure_position: null,
        neckline_type: null,
        stretch: null,
        is_owned: false,
        size_label: "",
        chest_cm: "",
        waist_cm: "",
        shoulder_cm: "",
        field_confidence: null,
        manual_entry_required: true,
        fallback_reason:
          err?.message ||
          "Photo analysis failed. Please enter garment details manually.",
        image_data_url: selectedFile.dataUrl,
        image_filename: selectedFile.file.name,
      });
      navigate(ROUTES.confirm);
    } finally {
      setIsAnalyzing(false);
    }
  }

  function handleLoadSample(draft = SAMPLE_GARMENT_DRAFT) {
    setUploadError("");
    setGarmentDraft(draft);
    navigate(ROUTES.confirm);
  }

  function handleManualEntry() {
    setUploadError("");
    setGarmentDraft({
      source: "manual_fallback",
      name: "Upper-body garment",
      category: "shirt",
      colour: "",
      opening_type: null,
      closure_type: null,
      closure_position: null,
      neckline_type: null,
      stretch: null,
      is_owned: false,
      size_label: "",
      chest_cm: "",
      waist_cm: "",
      shoulder_cm: "",
      field_confidence: null,
      manual_entry_required: true,
      fallback_reason:
        "Manual entry selected. Fill in the garment details you know.",
      image_data_url: selectedFile?.dataUrl || null,
      image_filename: selectedFile?.file?.name || null,
    });
    navigate(ROUTES.confirm);
  }

  return (
    <div className="mx-auto max-w-5xl px-5 py-10 sm:px-8 sm:py-14">
      <PageHeader
        eyebrow="Step 1 · Choose a garment"
        title="Upload a photo, pick a sample, or enter details."
        description="Drop a JPEG or PNG photo (up to 4 MB) for AI style and fastening detection, try a sample garment with no setup, or enter details yourself."
        statusLabel={
          journey.sampleMode ? "Sample Mode Active" : "Photo Saved Locally"
        }
      />

      {storageWarning && (
        <Card padding="sm" className="mb-6 border-amber-300 bg-amber-50/80">
          <p className="text-sm text-amber-950">{storageWarning}</p>
        </Card>
      )}

      <div className="space-y-8">
        {/* Large drop area + equally prominent Choose photo button */}
        <Card className="space-y-6">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            className={`flex min-h-[260px] flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-10 text-center transition-colors ${
              isDragging
                ? "border-forest bg-forest/5"
                : "border-sand bg-ivory/60"
            }`}
          >
            <UploadIcon className="h-9 w-9 text-forest" />
            <h2 className="mt-4 font-serif text-2xl font-normal text-charcoal">
              Drop a garment photo here
            </h2>
            <p className="mt-2 max-w-md text-sm text-charcoal-muted">
              JPEG or PNG only, max 4 MB. Measurements are never guessed from
              photos — you&apos;ll review every detail next.
            </p>

            <input
              ref={fileInputRef}
              id="garment-photo-input"
              type="file"
              accept="image/jpeg,image/png"
              onChange={handleFileChange}
              className="sr-only"
            />

            <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
              <Button
                type="button"
                size="lg"
                variant="primary"
                onClick={() => fileInputRef.current?.click()}
                className="min-h-[52px]"
              >
                Choose photo
              </Button>

              {selectedFile && (
                <Button
                  type="button"
                  size="lg"
                  variant="secondary"
                  onClick={handleAnalyzePhoto}
                  disabled={isAnalyzing}
                  className="min-h-[52px]"
                >
                  {isAnalyzing ? "Analyzing photo..." : "Analyze photo"}
                </Button>
              )}
            </div>

            {(selectedFile || previewSrc) && (
              <div className="mt-6 space-y-2">
                <p className="text-sm font-medium text-charcoal">
                  Selected:{" "}
                  {selectedFile?.file?.name ||
                    existingDraft?.image_filename ||
                    "Garment photo"}
                </p>
                <img
                  src={selectedFile?.dataUrl || previewSrc}
                  alt="Selected reference garment preview"
                  className="mx-auto max-h-56 rounded-xl border border-sand object-contain"
                />
              </div>
            )}

            {existingDraft && !selectedFile && (
              <div className="mt-4">
                <Badge tone="accent">
                  Garment chosen: {existingDraft.name}
                </Badge>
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

          {/* Manual entry option */}
          <div className="stitch-line pt-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm font-medium text-charcoal">
                Prefer to skip the photo?
              </p>
              <p className="text-xs text-charcoal-muted">
                Enter garment category, neckline, opening, and closures
                manually.
              </p>
            </div>
            <Button
              type="button"
              size="lg"
              variant="secondary"
              onClick={handleManualEntry}
              className="min-h-[52px] shrink-0"
            >
              Enter details manually
            </Button>
          </div>
        </Card>

        {/* Sample gallery */}
        <section aria-labelledby="sample-gallery-heading" className="space-y-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <h2
                id="sample-gallery-heading"
                className="font-serif text-2xl font-normal text-charcoal"
              >
                Or pick a sample garment
              </h2>
              <p className="mt-1 text-sm text-charcoal-muted">
                No upload or setup needed — click any sample to review and
                confirm it.
              </p>
            </div>
            <Badge tone="neutral">Sample only</Badge>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            {SAMPLE_GALLERY.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => handleLoadSample(item.draft)}
                className="group flex flex-col overflow-hidden rounded-2xl border border-sand bg-surface p-4 text-left transition-colors hover:border-forest focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest cursor-pointer"
              >
                <img
                  src={item.image}
                  alt={item.alt}
                  className="aspect-[4/5] w-full rounded-xl border border-sand/60 bg-ivory object-cover"
                />
                <span className="mt-3 font-serif text-lg text-charcoal group-hover:text-forest">
                  {item.title}
                </span>
                <span className="mt-0.5 text-xs text-charcoal-muted">
                  {item.subtitle}
                </span>
              </button>
            ))}
          </div>
        </section>

        {!canContinue && (
          <p className="text-xs text-charcoal-muted">
            Continue disabled: choose a photo to analyze, pick a sample garment,
            or select Enter details manually first.
          </p>
        )}

        <div className="stitch-line pt-5 flex flex-col gap-3 sm:flex-row">
          <Button
            to={ROUTES.home}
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
            onClick={() => navigate(ROUTES.confirm)}
            className="min-h-[52px] w-full sm:w-auto"
          >
            Continue
          </Button>
        </div>
      </div>
    </div>
  );
}
