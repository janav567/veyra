import { useState } from "react";
import {
  Badge,
  Button,
  Card,
  OptionGroup,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import {
  clearProfileStorage,
  loadProfileFromStorage,
  saveProfileToStorage,
} from "./profileStorage";

const YES_NO_UNKNOWN_OPTIONS = [
  { value: true, label: "Yes" },
  { value: false, label: "No" },
  { value: null, label: "Not sure" },
];

const IMPLANTED_DEVICE_OPTIONS = [
  { value: "yes", label: "Yes" },
  { value: "no", label: "No" },
  { value: "unknown", label: "Not sure" },
];

const MEASUREMENT_FIELDS = [
  {
    key: "chest_cm",
    label: "Chest (cm)",
    placeholder: "e.g. 96",
    hint: "Measure around the fullest part of your chest.",
  },
  {
    key: "bust_cm",
    label: "Bust (cm, optional)",
    placeholder: "e.g. 94",
    hint: "Used if chest measurement is left blank.",
  },
  {
    key: "waist_cm",
    label: "Waist (cm)",
    placeholder: "e.g. 82",
    hint: "Measure around your natural waist.",
  },
  {
    key: "shoulder_cm",
    label: "Shoulder width (cm)",
    placeholder: "e.g. 42",
    hint: "Measure across the back between shoulder points.",
  },
];

function validateProfile(profile) {
  const errors = [];
  for (const field of MEASUREMENT_FIELDS) {
    const raw = profile.measurements_cm[field.key];
    if (raw === "") continue;
    const num = Number(raw);
    if (!Number.isFinite(num) || num <= 0 || num > 300) {
      errors.push(`${field.label} must be between 1 and 300 cm.`);
    }
  }
  for (const [key, label] of [
    ["budget_max_inr", "Purchase budget"],
    ["rental_budget_max_inr", "Rental budget"],
  ]) {
    const raw = profile[key];
    if (raw === "") continue;
    const num = Number(raw);
    if (!Number.isFinite(num) || num < 0) {
      errors.push(`${label} must be 0 or greater.`);
    }
  }
  return errors;
}

export default function ProfilePage() {
  const [profile, setProfile] = useState(() => loadProfileFromStorage());
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessages, setErrorMessages] = useState([]);

  function updateMeasurement(key, value) {
    setProfile((prev) => ({
      ...prev,
      measurements_cm: {
        ...prev.measurements_cm,
        [key]: value,
      },
    }));
    setStatusMessage("");
  }

  function updateField(key, value) {
    setProfile((prev) => ({ ...prev, [key]: value }));
    setStatusMessage("");
  }

  function handleSave(event) {
    event.preventDefault();
    const errors = validateProfile(profile);
    if (errors.length > 0) {
      setErrorMessages(errors);
      setStatusMessage("");
      return;
    }
    const saved = saveProfileToStorage(profile);
    setProfile(saved);
    setErrorMessages([]);
    setStatusMessage("Profile saved in this browser only.");
  }

  function handleClear() {
    const cleared = clearProfileStorage();
    setProfile(cleared);
    setErrorMessages([]);
    setStatusMessage("Saved browser profile cleared.");
  }

  return (
    <div className="mx-auto max-w-3xl px-5 py-12 sm:px-8 sm:py-16">
      <PageHeader
        eyebrow="Personal Dressing Profile"
        title="Your measurements, comfort needs, and budget."
        description="Fill in only what you want to share. Leave anything blank or choose 'Not sure' and VEYRA will treat it as unknown."
        statusLabel="Stored in browser only"
        actions={
          <Button to={ROUTES.discover} variant="secondary" size="lg">
            Evaluate a Garment
          </Button>
        }
      />

      <Card className="mb-8 border-forest/25 bg-forest/5" padding="sm">
        <div className="flex flex-col gap-2 text-sm text-charcoal">
          <p className="font-medium text-forest">Privacy notice</p>
          <p className="text-charcoal-muted leading-relaxed">
            Your dressing profile — including implanted-device safety status —
            is stored only in this browser&apos;s{" "}
            <code className="rounded bg-sand-light px-1.5 py-0.5 text-xs">
              localStorage
            </code>
            . It is never written to the backend database. It is sent inline
            only when you ask to evaluate a garment.
          </p>
        </div>
      </Card>

      <form onSubmit={handleSave} className="space-y-8" noValidate>
        {/* Measurements */}
        <Card className="space-y-6">
          <div>
            <Badge tone="neutral">Step 1</Badge>
            <h2 className="mt-3 font-serif text-2xl font-normal text-charcoal">
              Body measurements (cm)
            </h2>
            <p className="mt-1.5 text-sm text-charcoal-muted">
              Optional. Used to estimate upper-body ease against garment
              measurements you enter. Never guessed from photos.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            {MEASUREMENT_FIELDS.map((field) => {
              const inputId = `profile-${field.key}`;
              const hintId = `${inputId}-hint`;
              return (
                <div key={field.key} className="flex flex-col gap-2">
                  <label
                    htmlFor={inputId}
                    className="text-sm font-medium text-charcoal"
                  >
                    {field.label}
                  </label>
                  <input
                    id={inputId}
                    type="number"
                    inputMode="decimal"
                    min="1"
                    max="300"
                    step="0.5"
                    placeholder={field.placeholder}
                    value={profile.measurements_cm[field.key]}
                    onChange={(e) =>
                      updateMeasurement(field.key, e.target.value)
                    }
                    aria-describedby={hintId}
                    className="min-h-[52px] w-full rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal placeholder:text-charcoal-muted/60 focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
                  />
                  <p id={hintId} className="text-xs text-charcoal-muted">
                    {field.hint}
                  </p>
                </div>
              );
            })}
          </div>
        </Card>

        {/* Dressing needs */}
        <Card className="space-y-7">
          <div>
            <Badge tone="neutral">Step 2</Badge>
            <h2 className="mt-3 font-serif text-2xl font-normal text-charcoal">
              Dressing needs
            </h2>
            <p className="mt-1.5 text-sm text-charcoal-muted">
              Use tap/click, Tab, or Arrow keys to choose what applies to you.
            </p>
          </div>

          <OptionGroup
            legend="One-handed dressing"
            description="Helps flag fasteners or back openings that need two hands."
            name="one_handed_dressing"
            options={YES_NO_UNKNOWN_OPTIONS}
            value={profile.one_handed_dressing}
            onChange={(val) => updateField("one_handed_dressing", val)}
          />

          <OptionGroup
            legend="Limited grip strength"
            description="Helps flag small buttons, hooks, stiff snaps, or tiny zipper pulls."
            name="limited_grip"
            options={YES_NO_UNKNOWN_OPTIONS}
            value={profile.limited_grip}
            onChange={(val) => updateField("limited_grip", val)}
          />

          <OptionGroup
            legend="Limited overhead reach"
            description="Helps flag pullovers, narrow necklines, and back closures."
            name="limited_overhead_reach"
            options={YES_NO_UNKNOWN_OPTIONS}
            value={profile.limited_overhead_reach}
            onChange={(val) => updateField("limited_overhead_reach", val)}
          />
        </Card>

        {/* Implanted device safety */}
        <Card className="space-y-5 border-amber-300/70 bg-amber-50/40">
          <div>
            <Badge tone="warning">Safety Check</Badge>
            <h2 className="mt-3 font-serif text-2xl font-normal text-charcoal">
              Implanted medical device
            </h2>
            <p className="mt-1.5 text-sm text-charcoal-muted leading-relaxed">
              Magnetic closures are <strong>never</strong> recommended if your
              answer is <strong>Yes</strong> or <strong>Not sure</strong>.
            </p>
          </div>

          <OptionGroup
            legend="Do you have an implanted device (for example, a pacemaker)?"
            name="implanted_device"
            options={IMPLANTED_DEVICE_OPTIONS}
            value={profile.implanted_device}
            onChange={(val) => updateField("implanted_device", val)}
          />
        </Card>

        {/* Budget */}
        <Card className="space-y-6">
          <div>
            <Badge tone="neutral">Step 3</Badge>
            <h2 className="mt-3 font-serif text-2xl font-normal text-charcoal">
              Budget (INR)
            </h2>
            <p className="mt-1.5 text-sm text-charcoal-muted">
              Evaluations compare price or rental fee plus any sample alteration
              cost against these limits. Refundable rental deposits are shown
              separately.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <div className="flex flex-col gap-2">
              <label
                htmlFor="profile-budget-max"
                className="text-sm font-medium text-charcoal"
              >
                Max purchase budget (INR)
              </label>
              <input
                id="profile-budget-max"
                type="number"
                inputMode="decimal"
                min="0"
                step="50"
                placeholder="e.g. 2500"
                value={profile.budget_max_inr}
                onChange={(e) => updateField("budget_max_inr", e.target.value)}
                className="min-h-[52px] w-full rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal placeholder:text-charcoal-muted/60 focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
              />
            </div>

            <div className="flex flex-col gap-2">
              <label
                htmlFor="profile-rental-budget-max"
                className="text-sm font-medium text-charcoal"
              >
                Max rental fee budget (INR)
              </label>
              <input
                id="profile-rental-budget-max"
                type="number"
                inputMode="decimal"
                min="0"
                step="50"
                placeholder="e.g. 900"
                value={profile.rental_budget_max_inr}
                onChange={(e) =>
                  updateField("rental_budget_max_inr", e.target.value)
                }
                className="min-h-[52px] w-full rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal placeholder:text-charcoal-muted/60 focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest"
              />
            </div>
          </div>
        </Card>

        {errorMessages.length > 0 && (
          <div
            role="alert"
            className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
          >
            <p className="font-medium">Please check these fields:</p>
            <ul className="mt-1.5 list-disc pl-5 space-y-1">
              {errorMessages.map((msg) => (
                <li key={msg}>{msg}</li>
              ))}
            </ul>
          </div>
        )}

        {statusMessage && (
          <div
            role="status"
            aria-live="polite"
            className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-medium text-emerald-900"
          >
            {statusMessage}
            {profile.updated_at && (
              <span className="ml-2 font-normal text-emerald-800">
                (Updated {new Date(profile.updated_at).toLocaleString()})
              </span>
            )}
          </div>
        )}

        <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center">
          <Button type="submit" size="lg" className="min-h-[52px] w-full sm:w-auto">
            Save Profile Locally
          </Button>
          <Button
            to={ROUTES.discover}
            variant="secondary"
            size="lg"
            className="min-h-[52px] w-full sm:w-auto"
          >
            Continue to Garment Check
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="lg"
            onClick={handleClear}
            className="min-h-[52px] w-full sm:w-auto sm:ml-auto"
          >
            Clear Saved Profile
          </Button>
        </div>
      </form>
    </div>
  );
}
