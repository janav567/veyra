import { useEffect, useRef, useState } from "react";
import {
  Badge,
  Button,
  Card,
  PageHeader,
  UploadIcon,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import {
  fetchTryOnConfig,
  resolveApiUrl,
  submitTryOn,
} from "../../services/api";

const MAX_IMAGE_BYTES = 4 * 1024 * 1024;
const ALLOWED_TYPES = ["image/jpeg", "image/png"];
const VISITOR_STORAGE_KEY = "veyra.visitorId.v1";
const AI_PREVIEW_LABEL = "AI-generated appearance preview, not a fit check";

function getOrCreateVisitorId() {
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

function validateImageFile(file) {
  if (!file) return "Please choose a JPEG or PNG image.";
  if (!ALLOWED_TYPES.includes(file.type)) {
    return "Only JPEG and PNG images are supported.";
  }
  if (file.size > MAX_IMAGE_BYTES) {
    return "Each image must be 4 MB or smaller.";
  }
  return "";
}

export default function TryOnPage() {
  const personInputRef = useRef(null);
  const garmentInputRef = useRef(null);

  const [visitorId] = useState(() => getOrCreateVisitorId());
  const [config, setConfig] = useState(null);
  const [configError, setConfigError] = useState("");

  const [personFile, setPersonFile] = useState(null);
  const [personPreview, setPersonPreview] = useState(null);
  const [garmentFile, setGarmentFile] = useState(null);
  const [garmentPreview, setGarmentPreview] = useState(null);

  const [title, setTitle] = useState("");
  const [consentChecked, setConsentChecked] = useState(false);

  const [formError, setFormError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchTryOnConfig(visitorId, controller.signal)
      .then((data) => {
        setConfig(data);
        setConfigError("");
      })
      .catch((err) => {
        if (err.name === "AbortError") return;
        setConfigError(err.message || "Could not reach try-on service.");
      });
    return () => controller.abort();
  }, [visitorId]);

  useEffect(() => {
    return () => {
      if (personPreview) URL.revokeObjectURL(personPreview);
    };
  }, [personPreview]);

  useEffect(() => {
    return () => {
      if (garmentPreview) URL.revokeObjectURL(garmentPreview);
    };
  }, [garmentPreview]);

  function handleSelectPerson(event) {
    const file = event.target.files?.[0];
    setFormError("");
    if (!file) return;
    const err = validateImageFile(file);
    if (err) {
      setFormError(`Person photo: ${err}`);
      return;
    }
    if (personPreview) URL.revokeObjectURL(personPreview);
    setPersonFile(file);
    setPersonPreview(URL.createObjectURL(file));
    setResult(null);
  }

  function handleSelectGarment(event) {
    const file = event.target.files?.[0];
    setFormError("");
    if (!file) return;
    const err = validateImageFile(file);
    if (err) {
      setFormError(`Garment photo: ${err}`);
      return;
    }
    if (garmentPreview) URL.revokeObjectURL(garmentPreview);
    setGarmentFile(file);
    setGarmentPreview(URL.createObjectURL(file));
    setResult(null);
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError("");

    const personErr = validateImageFile(personFile);
    if (personErr) {
      setFormError(`Person photo: ${personErr}`);
      return;
    }
    const garmentErr = validateImageFile(garmentFile);
    if (garmentErr) {
      setFormError(`Garment photo: ${garmentErr}`);
      return;
    }
    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
      setFormError("Please enter a short garment title (for example, 'Linen button-front shirt').");
      return;
    }
    if (!consentChecked) {
      setFormError("Please confirm that this photo shows an adult who consents to virtual try-on.");
      return;
    }

    setIsSubmitting(true);
    setResult(null);
    try {
      const [personBase64, garmentBase64] = await Promise.all([
        readFileAsBase64(personFile),
        readFileAsBase64(garmentFile),
      ]);
      const response = await submitTryOn(
        {
          person_image_base64: personBase64,
          person_mime_type: personFile.type,
          garment_image_base64: garmentBase64,
          garment_mime_type: garmentFile.type,
          title: trimmedTitle,
          consent_confirmed: true,
          adult_confirmation: true,
        },
        visitorId
      );
      setResult(response);
      // Refresh remaining quota counts after request completes.
      fetchTryOnConfig(visitorId)
        .then(setConfig)
        .catch(() => {});
    } catch (err) {
      setFormError(err?.message || "Virtual try-on failed. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  const canSubmit =
    Boolean(personFile) &&
    Boolean(garmentFile) &&
    Boolean(title.trim()) &&
    consentChecked &&
    !isSubmitting;

  return (
    <div className="mx-auto max-w-4xl px-5 py-12 sm:px-8 sm:py-16">
      <PageHeader
        eyebrow="Virtual Try-On"
        title="Preview an outfit before you decide."
        description="Upload a photo of one consenting adult and a garment image (JPEG or PNG, max 4 MB each). All API calls run securely on the server — your API key never leaves the backend."
        statusLabel={
          config?.mock_mode ? "MOCK_TRYON Mode · No Credits" : "Backend-Only API"
        }
        actions={
          <Button to={ROUTES.discover} variant="secondary" size="lg">
            Run Fit Check (J2)
          </Button>
        }
      />

      {config?.mock_mode && (
        <Card padding="sm" className="mb-8 border-amber-300 bg-amber-50/80">
          <div className="flex flex-wrap items-center gap-2 text-sm text-amber-950">
            <Badge tone="warning">Mock Mode</Badge>
            <span>
              <strong>MOCK_TRYON</strong> is enabled on the backend. Previews
              are simulated locally and spend zero Clothsy credits.
            </span>
          </div>
        </Card>
      )}

      {config && !config.mock_mode && (
        <Card padding="sm" className="mb-8 border-sand bg-ivory/70">
          <p className="text-sm text-charcoal-muted">
            Live try-on quota remaining today:{" "}
            <strong className="text-charcoal">
              {config.visitor_remaining} of {config.visitor_daily_limit}
            </strong>{" "}
            for you ·{" "}
            <strong className="text-charcoal">
              {config.daily_remaining} of {config.daily_limit}
            </strong>{" "}
            total. Identical repeats use the cache and cost nothing.
          </p>
        </Card>
      )}

      {configError && (
        <p
          role="alert"
          className="mb-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-900"
        >
          {configError}
        </p>
      )}

      <form onSubmit={handleSubmit} className="space-y-8" noValidate>
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
          {/* Person photo */}
          <Card className="flex flex-col gap-4">
            <div>
              <h2 className="font-serif text-xl font-normal text-charcoal">
                1. Person photo
              </h2>
              <p className="mt-1 text-xs text-charcoal-muted">
                Clear photo of one consenting adult, ideally facing the camera.
                JPEG or PNG, max 4 MB.
              </p>
            </div>
            <input
              ref={personInputRef}
              id="tryon-person-input"
              type="file"
              accept="image/jpeg,image/png"
              onChange={handleSelectPerson}
              className="sr-only"
            />
            <Button
              type="button"
              variant="secondary"
              size="lg"
              onClick={() => personInputRef.current?.click()}
              className="min-h-[52px] w-full"
            >
              <UploadIcon className="h-5 w-5" />
              {personFile ? "Change Person Photo" : "Choose Person Photo"}
            </Button>
            {personPreview && (
              <div className="space-y-2 text-center">
                <img
                  src={personPreview}
                  alt="Selected person photo preview"
                  className="mx-auto max-h-56 rounded-xl border border-sand object-contain"
                />
                <p className="text-xs text-charcoal-muted">{personFile?.name}</p>
              </div>
            )}
          </Card>

          {/* Garment photo */}
          <Card className="flex flex-col gap-4">
            <div>
              <h2 className="font-serif text-xl font-normal text-charcoal">
                2. Garment photo
              </h2>
              <p className="mt-1 text-xs text-charcoal-muted">
                One upper-body garment per image works best. JPEG or PNG, max
                4 MB.
              </p>
            </div>
            <input
              ref={garmentInputRef}
              id="tryon-garment-input"
              type="file"
              accept="image/jpeg,image/png"
              onChange={handleSelectGarment}
              className="sr-only"
            />
            <Button
              type="button"
              variant="secondary"
              size="lg"
              onClick={() => garmentInputRef.current?.click()}
              className="min-h-[52px] w-full"
            >
              <UploadIcon className="h-5 w-5" />
              {garmentFile ? "Change Garment Photo" : "Choose Garment Photo"}
            </Button>
            {garmentPreview && (
              <div className="space-y-2 text-center">
                <img
                  src={garmentPreview}
                  alt="Selected garment photo preview"
                  className="mx-auto max-h-56 rounded-xl border border-sand object-contain"
                />
                <p className="text-xs text-charcoal-muted">{garmentFile?.name}</p>
              </div>
            )}
          </Card>
        </div>

        {/* Title */}
        <Card className="space-y-3">
          <label
            htmlFor="tryon-title-input"
            className="block font-serif text-xl font-normal text-charcoal"
          >
            3. Garment title
          </label>
          <p className="text-sm text-charcoal-muted">
            Helps the try-on engine place the garment properly and is part of
            the cache key so repeated previews cost nothing.
          </p>
          <input
            id="tryon-title-input"
            type="text"
            maxLength={120}
            required
            placeholder="e.g. Relaxed ivory linen button-front shirt"
            value={title}
            onChange={(e) => {
              setTitle(e.target.value);
              setFormError("");
            }}
            className="min-h-[52px] w-full rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal placeholder:text-charcoal-muted/60 focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
          />
        </Card>

        {/* Consent */}
        <Card className="border-forest/30 bg-forest/5" padding="sm">
          <label
            htmlFor="tryon-consent-checkbox"
            className="flex min-h-[56px] cursor-pointer items-center gap-4 rounded-xl p-2"
          >
            <input
              id="tryon-consent-checkbox"
              type="checkbox"
              checked={consentChecked}
              onChange={(e) => {
                setConsentChecked(e.target.checked);
                setFormError("");
              }}
              className="h-6 w-6 shrink-0 accent-forest"
            />
            <span className="text-sm sm:text-base font-medium text-charcoal">
              I confirm this photo shows an adult who consents to virtual
              try-on. No photos of minors.
            </span>
          </label>
        </Card>

        {formError && (
          <div
            role="alert"
            className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
          >
            {formError}
          </div>
        )}

        <Button
          type="submit"
          size="lg"
          disabled={!canSubmit}
          className="min-h-[52px] w-full sm:w-auto"
        >
          {isSubmitting ? "Generating Preview..." : "Generate Try-On Preview"}
        </Button>
      </form>

      {/* Result */}
      {result && (
        <section aria-live="polite" className="mt-10 space-y-6">
          {result.status === "failed" ? (
            <Card className="border-rose-200 bg-rose-50/70 space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone="danger">Try-On Failed</Badge>
                {result.error?.code && (
                  <span className="text-xs font-mono text-rose-800">
                    {result.error.code}
                  </span>
                )}
              </div>
              <p className="text-sm text-rose-950 font-medium">
                {result.error?.message ||
                  "The try-on could not be completed. Please try again."}
              </p>
              {result.provider_status_note && (
                <p className="text-xs text-rose-800">
                  {result.provider_status_note}
                </p>
              )}
            </Card>
          ) : (
            <Card className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-2">
                  {result.is_mock && (
                    <Badge tone="warning">Mock Preview · Not Real</Badge>
                  )}
                  {result.cached && (
                    <Badge tone="accent">Cached · 0 credits used</Badge>
                  )}
                  <Badge tone="neutral">{AI_PREVIEW_LABEL}</Badge>
                </div>
                <span className="text-xs text-charcoal-muted font-mono">
                  {result.job_id}
                </span>
              </div>

              <figure className="space-y-3 text-center">
                <img
                  src={resolveApiUrl(result.result_url)}
                  alt={`${result.ai_label || AI_PREVIEW_LABEL} of ${result.title}`}
                  className="mx-auto max-h-[540px] w-full rounded-2xl border border-sand bg-ivory object-contain"
                />
                <figcaption className="text-sm font-medium text-forest">
                  {result.ai_label || AI_PREVIEW_LABEL}
                </figcaption>
              </figure>

              {result.provider_status_note && (
                <p className="text-xs text-charcoal-muted text-center">
                  {result.provider_status_note}
                </p>
              )}

              <div className="rounded-xl border border-sand/70 bg-ivory/60 p-4 text-sm text-charcoal-muted flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <span>
                  Want real ease, dressing-access, and budget checks for this
                  garment?
                </span>
                <Button to={ROUTES.discover} variant="secondary" size="sm">
                  Evaluate Fit &amp; Dressing (J2)
                </Button>
              </div>
            </Card>
          )}
        </section>
      )}
    </div>
  );
}
