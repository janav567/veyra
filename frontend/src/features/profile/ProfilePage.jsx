import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Badge,
  Button,
  Card,
  OptionGroup,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";
import { useJourney } from "../journey/JourneyContext";
import { validateProfileValues } from "../journey/journeyStore";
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
    hint: "Around the fullest part of your chest.",
  },
  {
    key: "bust_cm",
    label: "Bust (cm, optional)",
    placeholder: "e.g. 94",
    hint: "Used if chest is left blank.",
  },
  {
    key: "waist_cm",
    label: "Waist (cm)",
    placeholder: "e.g. 82",
    hint: "Around your natural waist.",
  },
  {
    key: "shoulder_cm",
    label: "Shoulder width (cm)",
    placeholder: "e.g. 42",
    hint: "Across the back from shoulder point to shoulder point.",
  },
];

const MEASUREMENT_CAPTIONS = {
  chest_cm: "Fullest part of chest",
  bust_cm: "Fullest part of bust",
  waist_cm: "Natural waistline",
  shoulder_cm: "Across upper back",
};

function MeasurementGuideSvg({ activeKey }) {
  const isChest = activeKey === "chest_cm" || activeKey === "bust_cm";
  const isWaist = activeKey === "waist_cm";
  const isShoulder = activeKey === "shoulder_cm";

  return (
    <div className="rounded-xl border border-sand bg-ivory p-4 text-center">
      <svg
        viewBox="0 0 200 230"
        role="img"
        aria-label={`Diagram highlighting ${MEASUREMENT_CAPTIONS[activeKey] || "chest"} measurement`}
        className="mx-auto h-44 w-auto"
      >
        {/* Simple upper-body torso outline */}
        <path
          d="M78 26 C84 36 116 36 122 26 L154 42 L170 92 L148 100 L140 70 L138 205 L62 205 L60 70 L52 100 L30 92 L46 42 Z"
          fill="#ece7dc"
          stroke="#535a53"
          strokeWidth="2"
          strokeLinejoin="round"
        />

        {/* Shoulder guide */}
        <line
          x1="46"
          y1="42"
          x2="154"
          y2="42"
          stroke={isShoulder ? "#344b39" : "#d9d0c1"}
          strokeWidth={isShoulder ? "4" : "1.5"}
          strokeDasharray={isShoulder ? "6 4" : "4 4"}
        />
        {isShoulder && (
          <>
            <circle cx="46" cy="42" r="4.5" fill="#344b39" />
            <circle cx="154" cy="42" r="4.5" fill="#344b39" />
          </>
        )}

        {/* Chest / Bust guide */}
        <ellipse
          cx="100"
          cy="86"
          rx="41"
          ry="10"
          fill="none"
          stroke={isChest ? "#344b39" : "#d9d0c1"}
          strokeWidth={isChest ? "3.5" : "1.5"}
          strokeDasharray={isChest ? "6 4" : "4 4"}
        />

        {/* Waist guide */}
        <ellipse
          cx="100"
          cy="142"
          rx="36"
          ry="9"
          fill="none"
          stroke={isWaist ? "#344b39" : "#d9d0c1"}
          strokeWidth={isWaist ? "3.5" : "1.5"}
          strokeDasharray={isWaist ? "6 4" : "4 4"}
        />
      </svg>
      <p className="mt-2 text-xs font-medium text-forest">
        Showing: {MEASUREMENT_CAPTIONS[activeKey] || "Fullest part of chest"}
      </p>
    </div>
  );
}

export default function ProfilePage() {
  const navigate = useNavigate();
  const { journey, notifyProfileUpdated, resetJourney } = useJourney();
  const [profile, setProfile] = useState(() =>
    journey.sampleMode && journey.sampleProfile
      ? journey.sampleProfile
      : loadProfileFromStorage()
  );
  const [activeMeasurement, setActiveMeasurement] = useState("chest_cm");
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessages, setErrorMessages] = useState([]);

  const liveValidationErrors = validateProfileValues(profile);
  const canContinue = liveValidationErrors.length === 0;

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

  function handleContinue(event) {
    if (event) event.preventDefault();
    const errors = validateProfileValues(profile);
    if (errors.length > 0) {
      setErrorMessages(errors);
      setStatusMessage("");
      return;
    }

    if (journey.sampleMode) {
      notifyProfileUpdated(profile);
      navigate(ROUTES.discover);
      return;
    }

    const saved = saveProfileToStorage(profile);
    setProfile(saved);
    setErrorMessages([]);
    setStatusMessage("Profile saved in this browser only.");
    notifyProfileUpdated(saved);
    navigate(ROUTES.discover);
  }

  function handleSaveOnly() {
    const errors = validateProfileValues(profile);
    if (errors.length > 0) {
      setErrorMessages(errors);
      setStatusMessage("");
      return;
    }
    if (journey.sampleMode) {
      resetJourney();
    }
    const saved = saveProfileToStorage(profile);
    setProfile(saved);
    setErrorMessages([]);
    setStatusMessage("Profile saved in this browser only.");
    notifyProfileUpdated(saved);
  }

  function handleClear() {
    const cleared = clearProfileStorage();
    setProfile(cleared);
    setErrorMessages([]);
    setStatusMessage("Saved browser profile cleared.");
  }

  return (
    <div className="mx-auto max-w-4xl px-5 py-10 sm:px-8 sm:py-14">
      <PageHeader
        eyebrow="Step 3 · Your profile"
        title="Measurements, dressing needs, and budget."
        description="Share only what helps. Everything here is optional — leave any field blank or choose 'Not sure' and VEYRA keeps it private in this browser."
        statusLabel={
          journey.sampleMode ? "Sample Profile Active" : "Stored in browser only"
        }
      />

      {journey.sampleMode && (
        <Card padding="sm" className="mb-6 border-amber-300 bg-amber-50/80">
          <div className="flex flex-col gap-2 text-sm text-amber-950 sm:flex-row sm:items-center sm:justify-between">
            <p>
              <strong>Sample profile loaded:</strong> your saved browser
              profile is untouched.
            </p>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() => {
                resetJourney();
                setProfile(loadProfileFromStorage());
              }}
            >
              Switch to My Saved Profile
            </Button>
          </div>
        </Card>
      )}

      <p className="mb-8 rounded-xl border border-forest/20 bg-forest/5 px-4 py-3 text-sm text-charcoal-muted">
        <strong className="text-forest">Private by design:</strong> your profile
        and safety status stay only in this browser and are never saved to a
        server.
      </p>

      <form onSubmit={handleContinue} className="space-y-8" noValidate>
        {/* Group 1: Body measurements + interactive SVG guide */}
        <Card className="space-y-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <p className="text-xs font-medium text-forest">1 of 4 · Fit</p>
              <h2 className="mt-1 font-serif text-2xl font-normal text-charcoal">
                Body measurements (cm)
              </h2>
            </div>
            <Badge tone="neutral">Optional</Badge>
          </div>

          <div className="stitch-line pt-5 grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-start">
            <div className="lg:col-span-4">
              <MeasurementGuideSvg activeKey={activeMeasurement} />
            </div>

            <div className="lg:col-span-8 grid grid-cols-1 gap-5 sm:grid-cols-2">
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
                      onFocus={() => setActiveMeasurement(field.key)}
                      onClick={() => setActiveMeasurement(field.key)}
                      onChange={(e) =>
                        updateMeasurement(field.key, e.target.value)
                      }
                      aria-describedby={hintId}
                      disabled={journey.sampleMode}
                      className="min-h-[52px] w-full rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal placeholder:text-charcoal-muted/60 focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest disabled:opacity-60"
                    />
                    <p id={hintId} className="text-xs text-charcoal-muted">
                      {field.hint}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </Card>

        {/* Group 2: Accessibility needs (all optional, large selectable options) */}
        <Card className="space-y-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <p className="text-xs font-medium text-forest">
                2 of 4 · Dressing comfort
              </p>
              <h2 className="mt-1 font-serif text-2xl font-normal text-charcoal">
                Accessibility needs
              </h2>
              <p className="mt-1 text-sm text-charcoal-muted">
                All optional. Tap, click, or use Arrow keys to pick what applies.
              </p>
            </div>
            <Badge tone="neutral">All optional</Badge>
          </div>

          <div className="stitch-line pt-5 space-y-6">
            <OptionGroup
              legend="One-handed dressing"
              description="Flags tiny fasteners or back openings that need two hands."
              name="one_handed_dressing"
              options={YES_NO_UNKNOWN_OPTIONS}
              value={profile.one_handed_dressing}
              disabled={journey.sampleMode}
              onChange={(val) => updateField("one_handed_dressing", val)}
            />

            <OptionGroup
              legend="Limited grip strength"
              description="Flags small buttons, hooks, stiff snaps, or tiny zipper pulls."
              name="limited_grip"
              options={YES_NO_UNKNOWN_OPTIONS}
              value={profile.limited_grip}
              disabled={journey.sampleMode}
              onChange={(val) => updateField("limited_grip", val)}
            />

            <OptionGroup
              legend="Limited overhead reach"
              description="Flags pullovers, narrow necklines, and back closures."
              name="limited_overhead_reach"
              options={YES_NO_UNKNOWN_OPTIONS}
              value={profile.limited_overhead_reach}
              disabled={journey.sampleMode}
              onChange={(val) => updateField("limited_overhead_reach", val)}
            />
          </div>
        </Card>

        {/* Group 3: Implant safety question */}
        <Card className="space-y-5 border-amber-300/80 bg-amber-50/40">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <p className="text-xs font-medium text-amber-900">
                3 of 4 · Safety check
              </p>
              <h2 className="mt-1 font-serif text-2xl font-normal text-charcoal">
                Implanted medical device
              </h2>
            </div>
            <Badge tone="warning">Important for alterations</Badge>
          </div>
          <p className="text-sm text-charcoal-muted leading-relaxed">
            Magnetic closures are <strong>never</strong> suggested if your
            answer is <strong>Yes</strong> or <strong>Not sure</strong>.
          </p>

          <OptionGroup
            legend="Do you have an implanted medical device (such as a pacemaker)?"
            name="implanted_device"
            options={IMPLANTED_DEVICE_OPTIONS}
            value={profile.implanted_device}
            disabled={journey.sampleMode}
            onChange={(val) => updateField("implanted_device", val)}
          />
        </Card>

        {/* Group 4: Budget */}
        <Card className="space-y-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <p className="text-xs font-medium text-forest">4 of 4 · Budget</p>
              <h2 className="mt-1 font-serif text-2xl font-normal text-charcoal">
                Spending limits (INR)
              </h2>
              <p className="mt-1 text-sm text-charcoal-muted">
                Price or rental fee plus sample alteration cost is checked
                against these limits. Rental deposits are shown separately.
              </p>
            </div>
            <Badge tone="neutral">Optional</Badge>
          </div>

          <div className="stitch-line pt-5 grid grid-cols-1 gap-5 sm:grid-cols-2">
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
                disabled={journey.sampleMode}
                onChange={(e) => updateField("budget_max_inr", e.target.value)}
                className="min-h-[52px] w-full rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal placeholder:text-charcoal-muted/60 focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest disabled:opacity-60"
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
                disabled={journey.sampleMode}
                onChange={(e) =>
                  updateField("rental_budget_max_inr", e.target.value)
                }
                className="min-h-[52px] w-full rounded-xl border border-sand bg-surface px-4 py-3 text-base text-charcoal placeholder:text-charcoal-muted/60 focus:border-forest focus:outline-2 focus:outline-offset-2 focus:outline-forest disabled:opacity-60"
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
          </div>
        )}

        {!canContinue && (
          <p className="text-xs text-rose-800">
            Continue disabled: {liveValidationErrors[0]}
          </p>
        )}

        <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center">
          <Button
            to={ROUTES.confirm}
            variant="secondary"
            size="lg"
            className="min-h-[52px] w-full sm:w-auto"
          >
            Back
          </Button>
          <Button
            type="submit"
            size="lg"
            disabled={!canContinue}
            className="min-h-[52px] w-full sm:w-auto"
          >
            Continue
          </Button>
          {!journey.sampleMode && (
            <>
              <Button
                type="button"
                variant="secondary"
                size="lg"
                onClick={handleSaveOnly}
                className="min-h-[52px] w-full sm:w-auto"
              >
                Save Only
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
            </>
          )}
        </div>
      </form>
    </div>
  );
}
