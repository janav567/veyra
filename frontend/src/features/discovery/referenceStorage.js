export const REFERENCE_STORAGE_KEY = "veyra.confirmedReference.v1";

export function saveReferenceToStorage(reference) {
  const payload = {
    name: reference?.name || "Confirmed reference garment",
    category: reference?.category || null,
    colour: reference?.colour ? String(reference.colour).trim() : null,
    neckline_type: reference?.neckline_type || null,
    opening_type: reference?.opening_type || null,
    closure_type: reference?.closure_type || null,
    stretch: reference?.stretch || null,
    is_sample: Boolean(reference?.is_sample),
    own_garment: reference?.own_garment || null,
    user_confirmed: true,
    confirmed_at: new Date().toISOString(),
  };

  if (typeof window !== "undefined" && window.localStorage) {
    window.localStorage.setItem(REFERENCE_STORAGE_KEY, JSON.stringify(payload));
  }
  return payload;
}

export function loadReferenceFromStorage() {
  if (typeof window === "undefined" || !window.localStorage) {
    return null;
  }
  try {
    const raw = window.localStorage.getItem(REFERENCE_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object") return null;
    return parsed;
  } catch {
    return null;
  }
}

export function clearReferenceStorage() {
  if (typeof window !== "undefined" && window.localStorage) {
    window.localStorage.removeItem(REFERENCE_STORAGE_KEY);
  }
}
