export const PROFILE_STORAGE_KEY = "veyra.dressingProfile.v1";

export function createEmptyProfile() {
  return {
    measurements_cm: {
      chest_cm: "",
      bust_cm: "",
      waist_cm: "",
      shoulder_cm: "",
    },
    one_handed_dressing: null,
    limited_grip: null,
    limited_overhead_reach: null,
    implanted_device: "unknown",
    budget_max_inr: "",
    rental_budget_max_inr: "",
    updated_at: null,
  };
}

function normalizeTriBool(value) {
  if (value === true || value === false) return value;
  return null;
}

function normalizeImplantedDevice(value) {
  if (value === "yes" || value === "no" || value === "unknown") return value;
  return "unknown";
}

function normalizeNumberField(value) {
  if (value === null || value === undefined || value === "") return "";
  return String(value);
}

export function loadProfileFromStorage() {
  const fallback = createEmptyProfile();
  if (typeof window === "undefined" || !window.localStorage) {
    return fallback;
  }

  try {
    const raw = window.localStorage.getItem(PROFILE_STORAGE_KEY);
    if (!raw) return fallback;
    const parsed = JSON.parse(raw);
    const meas = parsed?.measurements_cm || {};

    return {
      measurements_cm: {
        chest_cm: normalizeNumberField(meas.chest_cm),
        bust_cm: normalizeNumberField(meas.bust_cm),
        waist_cm: normalizeNumberField(meas.waist_cm),
        shoulder_cm: normalizeNumberField(meas.shoulder_cm),
      },
      one_handed_dressing: normalizeTriBool(parsed?.one_handed_dressing),
      limited_grip: normalizeTriBool(parsed?.limited_grip),
      limited_overhead_reach: normalizeTriBool(parsed?.limited_overhead_reach),
      implanted_device: normalizeImplantedDevice(parsed?.implanted_device),
      budget_max_inr: normalizeNumberField(parsed?.budget_max_inr),
      rental_budget_max_inr: normalizeNumberField(parsed?.rental_budget_max_inr),
      updated_at: typeof parsed?.updated_at === "string" ? parsed.updated_at : null,
    };
  } catch {
    return fallback;
  }
}

export function saveProfileToStorage(profile) {
  const record = {
    measurements_cm: {
      chest_cm: normalizeNumberField(profile?.measurements_cm?.chest_cm),
      bust_cm: normalizeNumberField(profile?.measurements_cm?.bust_cm),
      waist_cm: normalizeNumberField(profile?.measurements_cm?.waist_cm),
      shoulder_cm: normalizeNumberField(profile?.measurements_cm?.shoulder_cm),
    },
    one_handed_dressing: normalizeTriBool(profile?.one_handed_dressing),
    limited_grip: normalizeTriBool(profile?.limited_grip),
    limited_overhead_reach: normalizeTriBool(profile?.limited_overhead_reach),
    implanted_device: normalizeImplantedDevice(profile?.implanted_device),
    budget_max_inr: normalizeNumberField(profile?.budget_max_inr),
    rental_budget_max_inr: normalizeNumberField(profile?.rental_budget_max_inr),
    updated_at: new Date().toISOString(),
  };

  if (typeof window !== "undefined" && window.localStorage) {
    window.localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(record));
  }
  return record;
}

export function clearProfileStorage() {
  if (typeof window !== "undefined" && window.localStorage) {
    window.localStorage.removeItem(PROFILE_STORAGE_KEY);
  }
  return createEmptyProfile();
}

export function hasSavedProfile() {
  if (typeof window === "undefined" || !window.localStorage) return false;
  return Boolean(window.localStorage.getItem(PROFILE_STORAGE_KEY));
}

function parsePositiveNumberOrNull(raw) {
  if (raw === "" || raw === null || raw === undefined) return null;
  const num = Number(raw);
  if (!Number.isFinite(num) || num <= 0 || num > 300) return null;
  return num;
}

function parseNonNegativeMoneyOrNull(raw) {
  if (raw === "" || raw === null || raw === undefined) return null;
  const num = Number(raw);
  if (!Number.isFinite(num) || num < 0) return null;
  return num.toFixed(2);
}

/**
 * Convert the browser-stored profile into the exact UserProfileBase payload
 * accepted by POST /api/evaluate (no extra keys).
 */
export function toEvaluationProfilePayload(profile) {
  const meas = profile?.measurements_cm || {};
  const measurements = {
    chest_cm: parsePositiveNumberOrNull(meas.chest_cm),
    bust_cm: parsePositiveNumberOrNull(meas.bust_cm),
    waist_cm: parsePositiveNumberOrNull(meas.waist_cm),
    shoulder_cm: parsePositiveNumberOrNull(meas.shoulder_cm),
  };
  const hasAnyMeasurement = Object.values(measurements).some((v) => v !== null);

  return {
    measurements_cm: hasAnyMeasurement ? measurements : null,
    currency: "INR",
    budget_max_inr: parseNonNegativeMoneyOrNull(profile?.budget_max_inr),
    rental_budget_max_inr: parseNonNegativeMoneyOrNull(
      profile?.rental_budget_max_inr
    ),
    one_handed_dressing: normalizeTriBool(profile?.one_handed_dressing),
    limited_grip: normalizeTriBool(profile?.limited_grip),
    limited_overhead_reach: normalizeTriBool(profile?.limited_overhead_reach),
    implanted_device: normalizeImplantedDevice(profile?.implanted_device),
  };
}
