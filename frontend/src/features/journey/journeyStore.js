import {
  hasSavedProfile,
  loadProfileFromStorage,
  toEvaluationProfilePayload,
} from "../profile/profileStorage.js";

export const JOURNEY_STORAGE_KEY = "veyra.journeyState.v1";

export const STAGE_PATHS = [
  "/",
  "/profile",
  "/analyze",
  "/confirm",
  "/discover",
  "/compare",
  "/decision",
];

export const PROGRESS_STAGES = [
  { id: "profile", path: "/profile", label: "1. Profile" },
  { id: "analyze", path: "/analyze", label: "2. Choose" },
  { id: "confirm", path: "/confirm", label: "3. Confirm" },
  { id: "discover", path: "/discover", label: "4. Results" },
  { id: "compare", path: "/compare", label: "5. Compare" },
  { id: "decision", path: "/decision", label: "6. Decision" },
];

export const SAMPLE_PROFILE = {
  measurements_cm: {
    chest_cm: "96",
    bust_cm: "",
    waist_cm: "82",
    shoulder_cm: "42",
  },
  one_handed_dressing: true,
  limited_grip: true,
  limited_overhead_reach: false,
  implanted_device: "unknown",
  budget_max_inr: "2500",
  rental_budget_max_inr: "900",
  updated_at: "sample",
};

export const SAMPLE_GARMENT_DRAFT = {
  source: "sample",
  name: "Sample Pre-owned Ivory Cotton Shirt",
  category: "shirt",
  colour: "ivory",
  opening_type: "full_front",
  closure_type: "buttons",
  closure_position: "front",
  neckline_type: "collar",
  stretch: "none",
  is_owned: false,
  size_label: "M",
  chest_cm: "106",
  waist_cm: "92",
  shoulder_cm: "44",
  field_confidence: {
    category: 0.96,
    colour: 0.91,
    opening_type: 0.94,
    closure_type: 0.92,
    neckline_type: 0.9,
    stretch: 0.85,
  },
  manual_entry_required: false,
  fallback_reason: null,
  image_data_url: null,
  image_filename: "sample-shirt.svg",
};

export function createInitialJourneyState() {
  return {
    sampleMode: false,
    sampleProfile: null,
    garmentDraft: null,
    confirmedReference: null,
    selectedIds: [],
    finalChoice: null,
    profileFingerprint: null,
    referenceFingerprint: null,
    invalidationNotice: "",
  };
}

export function validateProfileValues(profile) {
  if (!profile || typeof profile !== "object") {
    return ["Profile is missing."];
  }
  const errors = [];
  const meas = profile.measurements_cm || {};
  for (const [key, label] of [
    ["chest_cm", "Chest (cm)"],
    ["bust_cm", "Bust (cm)"],
    ["waist_cm", "Waist (cm)"],
    ["shoulder_cm", "Shoulder width (cm)"],
  ]) {
    const raw = meas[key];
    if (raw === "" || raw === null || raw === undefined) continue;
    const num = Number(raw);
    if (!Number.isFinite(num) || num <= 0 || num > 300) {
      errors.push(`${label} must be between 1 and 300 cm.`);
    }
  }
  for (const [key, label] of [
    ["budget_max_inr", "Purchase budget"],
    ["rental_budget_max_inr", "Rental budget"],
  ]) {
    const raw = profile[key];
    if (raw === "" || raw === null || raw === undefined) continue;
    const num = Number(raw);
    if (!Number.isFinite(num) || num < 0) {
      errors.push(`${label} must be 0 or greater.`);
    }
  }
  return errors;
}

export function computeProfileFingerprint(profile) {
  if (!profile) return "none";
  const payload = toEvaluationProfilePayload(profile);
  return JSON.stringify(payload);
}

export function computeReferenceFingerprint(ref) {
  if (!ref) return "none";
  return JSON.stringify({
    name: ref.name || "",
    category: ref.category || null,
    colour: ref.colour || null,
    opening_type: ref.opening_type || null,
    closure_type: ref.closure_type || null,
    closure_position: ref.closure_position || null,
    neckline_type: ref.neckline_type || null,
    stretch: ref.stretch || null,
    is_owned: Boolean(ref.is_owned),
    own_garment: ref.own_garment || null,
  });
}

export function isProfileStageComplete(journeyState, storage = globalThis?.localStorage) {
  if (journeyState?.sampleMode && journeyState?.sampleProfile) {
    return validateProfileValues(journeyState.sampleProfile).length === 0;
  }
  if (!storage) return false;
  try {
    const raw = storage.getItem("veyra.dressingProfile.v1");
    if (!raw) return false;
    const parsed = JSON.parse(raw);
    return Boolean(parsed?.updated_at) && validateProfileValues(parsed).length === 0;
  } catch {
    return false;
  }
}

export function getActiveProfileObject(journeyState, storage = globalThis?.localStorage) {
  if (journeyState?.sampleMode && journeyState?.sampleProfile) {
    return journeyState.sampleProfile;
  }
  if (storage === globalThis?.localStorage) {
    return loadProfileFromStorage();
  }
  try {
    const raw = storage?.getItem("veyra.dressingProfile.v1");
    return raw ? JSON.parse(raw) : SAMPLE_PROFILE;
  } catch {
    return null;
  }
}

export function hasJourneyProgress(journeyState) {
  if (!journeyState) return false;
  return Boolean(
    journeyState.sampleMode ||
      journeyState.garmentDraft ||
      journeyState.confirmedReference ||
      (Array.isArray(journeyState.selectedIds) &&
        journeyState.selectedIds.length > 0) ||
      journeyState.finalChoice
  );
}

export function getStageUnlockStatus(journeyState, storage = globalThis?.localStorage) {
  const profileValid = isProfileStageComplete(journeyState, storage);
  const garmentChosen = Boolean(journeyState?.garmentDraft);
  const garmentConfirmed = Boolean(
    journeyState?.confirmedReference?.user_confirmed === true
  );
  const selectedCount = Array.isArray(journeyState?.selectedIds)
    ? journeyState.selectedIds.length
    : 0;
  const optionsSelected = selectedCount >= 1 && selectedCount <= 3;
  const finalChosen = Boolean(
    journeyState?.finalChoice &&
      journeyState?.finalChoice?.id &&
      (journeyState?.selectedIds || []).includes(journeyState.finalChoice.id)
  );

  return {
    "/": true,
    "/analyze": true,
    "/confirm": garmentChosen,
    "/profile": garmentChosen && garmentConfirmed,
    "/discover": garmentChosen && garmentConfirmed && profileValid,
    "/compare":
      garmentChosen && garmentConfirmed && profileValid && optionsSelected,
    "/decision":
      garmentChosen &&
      garmentConfirmed &&
      profileValid &&
      optionsSelected &&
      finalChosen,
  };
}

/**
 * Return null when `targetPath` is unlocked; otherwise return the earliest
 * incomplete stage path to redirect to.
 */
export function resolveGuardedRoute(
  targetPath,
  journeyState,
  storage = globalThis?.localStorage
) {
  const cleanPath = targetPath.split("?")[0] || "/";
  const legacyMap = {
    "/shop": "/discover",
    "/resale": "/discover",
    "/rental": "/discover",
    "/adapt": "/discover",
    "/wardrobe": "/discover",
  };
  const stagePath = cleanPath.startsWith("/product/")
    ? "/discover"
    : legacyMap[cleanPath] || cleanPath;

  const unlocked = getStageUnlockStatus(journeyState, storage);
  if (unlocked[stagePath] === true) {
    return null;
  }

  if (!journeyState?.garmentDraft) {
    return "/analyze";
  }
  if (journeyState?.confirmedReference?.user_confirmed !== true) {
    return "/confirm";
  }
  if (!isProfileStageComplete(journeyState, storage)) {
    return "/profile";
  }
  const selectedCount = Array.isArray(journeyState?.selectedIds)
    ? journeyState.selectedIds.length
    : 0;
  if (selectedCount < 1 || selectedCount > 3) {
    return "/discover";
  }
  return "/compare";
}

export function applyProfileChangeInvalidation(journeyState, nextProfile) {
  const nextFp = computeProfileFingerprint(nextProfile);
  const prevFp = journeyState.profileFingerprint;
  if (!prevFp || prevFp === nextFp) {
    return {
      ...journeyState,
      profileFingerprint: nextFp,
    };
  }
  const hadSelections =
    (journeyState.selectedIds || []).length > 0 ||
    Boolean(journeyState.finalChoice);
  return {
    ...journeyState,
    profileFingerprint: nextFp,
    selectedIds: [],
    finalChoice: null,
    invalidationNotice: hadSelections
      ? "Your profile changed, so matches were recalculated and earlier selections were cleared."
      : journeyState.invalidationNotice,
  };
}

export function applyConfirmedReference(journeyState, nextReference) {
  const nextFp = computeReferenceFingerprint(nextReference);
  const prevFp = journeyState.referenceFingerprint;
  const changed = Boolean(prevFp && prevFp !== nextFp);
  const hadSelections =
    (journeyState.selectedIds || []).length > 0 ||
    Boolean(journeyState.finalChoice);

  if (!changed) {
    return {
      ...journeyState,
      confirmedReference: nextReference,
      referenceFingerprint: nextFp,
    };
  }

  return {
    ...journeyState,
    confirmedReference: nextReference,
    referenceFingerprint: nextFp,
    selectedIds: [],
    finalChoice: null,
    invalidationNotice: hadSelections
      ? "Your garment changed, so matches were recalculated and earlier selections were cleared."
      : journeyState.invalidationNotice,
  };
}

export function loadJourneyFromStorage(storage = globalThis?.localStorage) {
  const fallback = createInitialJourneyState();
  if (!storage) return fallback;
  try {
    const raw = storage.getItem(JOURNEY_STORAGE_KEY);
    if (!raw) return fallback;
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object") return fallback;
    return {
      ...fallback,
      ...parsed,
      selectedIds: Array.isArray(parsed.selectedIds)
        ? parsed.selectedIds.slice(0, 3)
        : [],
    };
  } catch {
    return fallback;
  }
}

/**
 * Persist journey state (including uploaded garment preview when it fits).
 * Handles browser storage QuotaExceededError gracefully by dropping the large
 * `image_data_url` from storage while keeping all structured fields intact.
 */
export function saveJourneyToStorage(
  journeyState,
  storage = globalThis?.localStorage
) {
  if (!storage) return { ok: true, quotaFallback: false };
  try {
    storage.setItem(JOURNEY_STORAGE_KEY, JSON.stringify(journeyState));
    return { ok: true, quotaFallback: false };
  } catch {
    try {
      const compact = {
        ...journeyState,
        garmentDraft: journeyState.garmentDraft
          ? {
              ...journeyState.garmentDraft,
              image_data_url: null,
            }
          : null,
      };
      storage.setItem(JOURNEY_STORAGE_KEY, JSON.stringify(compact));
      return {
        ok: true,
        quotaFallback: true,
        warning:
          "Browser storage limit reached: garment details were saved, but the photo preview could not be cached across refreshes.",
      };
    } catch {
      return {
        ok: false,
        quotaFallback: true,
        warning:
          "Browser storage is full. Your progress is kept for this session only.",
      };
    }
  }
}

export function clearJourneyStorage(storage = globalThis?.localStorage) {
  if (storage) {
    try {
      storage.removeItem(JOURNEY_STORAGE_KEY);
    } catch {
      // Ignore storage removal errors
    }
  }
  return createInitialJourneyState();
}

export { hasSavedProfile };
