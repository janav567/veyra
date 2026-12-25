import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
import test from "node:test";

import {
  SAMPLE_GARMENT_DRAFT,
  SAMPLE_PROFILE,
  applyConfirmedReference,
  applyProfileChangeInvalidation,
  createInitialJourneyState,
  getStageUnlockStatus,
  hasJourneyProgress,
  loadJourneyFromStorage,
  resolveGuardedRoute,
  saveJourneyToStorage,
} from "../src/features/journey/journeyStore.js";

function makeMemoryStorage({ quotaLimitBytes = Infinity } = {}) {
  const map = new Map();
  return {
    getItem(k) {
      return map.has(k) ? map.get(k) : null;
    },
    setItem(k, v) {
      if (String(v).length > quotaLimitBytes) {
        const err = new Error("QuotaExceededError");
        err.name = "QuotaExceededError";
        throw err;
      }
      map.set(k, String(v));
    },
    removeItem(k) {
      map.delete(k);
    },
  };
}

function saveValidProfile(storage, overrides = {}) {
  storage.setItem(
    "veyra.dressingProfile.v1",
    JSON.stringify({ ...SAMPLE_PROFILE, ...overrides, updated_at: "2026-12-25T00:00:00Z" })
  );
}

test("route guard redirects locked stages to earliest incomplete stage", () => {
  const storage = makeMemoryStorage();
  const state = createInitialJourneyState();

  // Empty state: /, /analyze open; everything else redirects to /analyze
  assert.equal(resolveGuardedRoute("/", state, storage), null);
  assert.equal(resolveGuardedRoute("/analyze", state, storage), null);
  assert.equal(resolveGuardedRoute("/confirm", state, storage), "/analyze");
  assert.equal(resolveGuardedRoute("/profile", state, storage), "/analyze");
  assert.equal(resolveGuardedRoute("/discover", state, storage), "/analyze");
  assert.equal(resolveGuardedRoute("/compare", state, storage), "/analyze");
  assert.equal(resolveGuardedRoute("/decision", state, storage), "/analyze");
  // Legacy routes also go through the guard
  assert.equal(resolveGuardedRoute("/shop", state, storage), "/analyze");
  assert.equal(resolveGuardedRoute("/rental", state, storage), "/analyze");

  // Garment chosen unlocks /confirm without requiring a profile, blocks /profile -> /confirm
  const withGarment = { ...state, garmentDraft: SAMPLE_GARMENT_DRAFT };
  assert.equal(resolveGuardedRoute("/confirm", withGarment, storage), null);
  assert.equal(resolveGuardedRoute("/profile", withGarment, storage), "/confirm");
  assert.equal(resolveGuardedRoute("/discover", withGarment, storage), "/confirm");

  // Confirmed reference unlocks /profile without a saved profile, blocks /discover -> /profile
  const withConfirmed = {
    ...withGarment,
    confirmedReference: { name: "Shirt", category: "shirt", user_confirmed: true },
  };
  assert.equal(resolveGuardedRoute("/profile", withConfirmed, storage), null);
  assert.equal(resolveGuardedRoute("/discover", withConfirmed, storage), "/profile");

  // Valid saved profile unlocks /discover, blocks /compare -> /discover
  saveValidProfile(storage);
  assert.equal(resolveGuardedRoute("/discover", withConfirmed, storage), null);
  assert.equal(resolveGuardedRoute("/compare", withConfirmed, storage), "/discover");
  assert.equal(resolveGuardedRoute("/shop", withConfirmed, storage), null);

  // 1-3 selected unlocks /compare, still blocks /decision -> /compare
  const withSelected = { ...withConfirmed, selectedIds: ["seed-listing-01"] };
  assert.equal(resolveGuardedRoute("/compare", withSelected, storage), null);
  assert.equal(resolveGuardedRoute("/decision", withSelected, storage), "/compare");

  // Final choice unlocks /decision (try-on is never required)
  const withFinal = {
    ...withSelected,
    finalChoice: { id: "seed-listing-01" },
  };
  assert.equal(resolveGuardedRoute("/decision", withFinal, storage), null);
});

test("profile or garment change invalidates stale selections and final choice; unchanged keeps them", () => {
  const storage = makeMemoryStorage();
  saveValidProfile(storage);

  let state = createInitialJourneyState();
  state = applyProfileChangeInvalidation(state, SAMPLE_PROFILE);
  state.garmentDraft = SAMPLE_GARMENT_DRAFT;
  state = applyConfirmedReference(state, {
    name: "Ivory Shirt",
    category: "shirt",
    colour: "ivory",
    neckline_type: "collar",
    user_confirmed: true,
  });
  state.selectedIds = ["seed-listing-01", "seed-listing-02"];
  state.finalChoice = { id: "seed-listing-01" };

  // Unchanged profile keeps selections and finalChoice
  const sameProfile = applyProfileChangeInvalidation(state, { ...SAMPLE_PROFILE });
  assert.deepEqual(sameProfile.selectedIds, ["seed-listing-01", "seed-listing-02"]);
  assert.deepEqual(sameProfile.finalChoice, { id: "seed-listing-01" });
  assert.equal(sameProfile.invalidationNotice, "");

  // Changed profile clears selections & finalChoice with notice
  const changedProfile = applyProfileChangeInvalidation(sameProfile, {
    ...SAMPLE_PROFILE,
    budget_max_inr: "1500",
  });
  assert.deepEqual(changedProfile.selectedIds, []);
  assert.equal(changedProfile.finalChoice, null);
  assert.match(changedProfile.invalidationNotice, /profile changed/i);

  // Re-select, then confirm unchanged reference -> keeps selections
  const reselected = {
    ...changedProfile,
    selectedIds: ["seed-listing-03"],
    finalChoice: { id: "seed-listing-03" },
    invalidationNotice: "",
  };
  const sameRef = applyConfirmedReference(reselected, {
    name: "Ivory Shirt",
    category: "shirt",
    colour: "ivory",
    neckline_type: "collar",
    user_confirmed: true,
  });
  assert.deepEqual(sameRef.selectedIds, ["seed-listing-03"]);
  assert.deepEqual(sameRef.finalChoice, { id: "seed-listing-03" });

  // Changed garment clears selections & finalChoice with notice
  const changedRef = applyConfirmedReference(sameRef, {
    name: "Navy Jacket",
    category: "jacket",
    colour: "navy",
    neckline_type: "collar",
    user_confirmed: true,
  });
  assert.deepEqual(changedRef.selectedIds, []);
  assert.equal(changedRef.finalChoice, null);
  assert.match(changedRef.invalidationNotice, /garment changed/i);
});

test("sample mode unlocks journey without overwriting saved localStorage profile", () => {
  const storage = makeMemoryStorage();
  saveValidProfile(storage, { budget_max_inr: "4200" });

  const sampleState = {
    ...createInitialJourneyState(),
    sampleMode: true,
    sampleProfile: SAMPLE_PROFILE,
    garmentDraft: SAMPLE_GARMENT_DRAFT,
  };
  const unlocked = getStageUnlockStatus(sampleState, storage);
  assert.equal(unlocked["/analyze"], true);
  assert.equal(unlocked["/confirm"], true);

  // Original saved profile remains intact
  const saved = JSON.parse(storage.getItem("veyra.dressingProfile.v1"));
  assert.equal(saved.budget_max_inr, "4200");
});

test("saveJourneyToStorage handles QuotaExceededError by dropping image_data_url", () => {
  const storage = makeMemoryStorage({ quotaLimitBytes: 900 });
  const bigImage = "data:image/jpeg;base64," + "A".repeat(1000);
  const state = {
    ...createInitialJourneyState(),
    garmentDraft: {
      ...SAMPLE_GARMENT_DRAFT,
      image_data_url: bigImage,
    },
  };

  const res = saveJourneyToStorage(state, storage);
  assert.equal(res.ok, true);
  assert.equal(res.quotaFallback, true);
  assert.match(res.warning, /storage limit/i);

  const reloaded = loadJourneyFromStorage(storage);
  assert.equal(reloaded.garmentDraft.name, SAMPLE_GARMENT_DRAFT.name);
  assert.equal(reloaded.garmentDraft.image_data_url, null);
});

test("full journey survives refresh and supports Back and Start over", () => {
  const storage = makeMemoryStorage();
  saveValidProfile(storage);

  let state = createInitialJourneyState();
  state = applyProfileChangeInvalidation(state, SAMPLE_PROFILE);
  state.garmentDraft = SAMPLE_GARMENT_DRAFT;
  state = applyConfirmedReference(state, {
    name: "Ivory Shirt",
    category: "shirt",
    colour: "ivory",
    neckline_type: "collared",
    user_confirmed: true,
  });
  state.selectedIds = ["seed-listing-01", "seed-listing-02"];
  state.finalChoice = { id: "seed-listing-01" };

  const saved = saveJourneyToStorage(state, storage);
  assert.equal(saved.ok, true);

  // Simulated browser refresh
  const afterRefresh = loadJourneyFromStorage(storage);
  const unlocked = getStageUnlockStatus(afterRefresh, storage);
  assert.equal(unlocked["/profile"], true);
  assert.equal(unlocked["/analyze"], true);
  assert.equal(unlocked["/confirm"], true);
  assert.equal(unlocked["/discover"], true);
  assert.equal(unlocked["/compare"], true);
  assert.equal(unlocked["/decision"], true);

  // Back to earlier stage still permitted
  assert.equal(resolveGuardedRoute("/compare", afterRefresh, storage), null);
  assert.equal(resolveGuardedRoute("/discover", afterRefresh, storage), null);
  assert.equal(resolveGuardedRoute("/profile", afterRefresh, storage), null);

  // Start over clears journey stages -> earliest incomplete is /analyze, and hasJourneyProgress is false
  const reset = createInitialJourneyState();
  assert.equal(hasJourneyProgress(reset), false);
  assert.equal(hasJourneyProgress(afterRefresh), true);
  assert.equal(resolveGuardedRoute("/decision", reset, storage), "/analyze");
});

test("user-facing journey screens avoid raw technical jargon", () => {
  const files = [
    "src/pages/HomePage.jsx",
    "src/features/profile/ProfilePage.jsx",
    "src/features/discovery/AnalyzePage.jsx",
    "src/features/discovery/ConfirmPage.jsx",
    "src/features/discovery/DiscoverPage.jsx",
    "src/features/marketplace/ComparePage.jsx",
    "src/features/marketplace/DecisionPage.jsx",
    "src/features/adaptation/TailorCard.jsx",
  ];
  const forbidden = ["MOCK_TRYON", "Live J2", "Deterministic Evaluation (J2)", "FastAPI"];
  for (const rel of files) {
    const content = fs.readFileSync(path.resolve(process.cwd(), "frontend", rel), "utf8");
    for (const term of forbidden) {
      assert.equal(
        content.includes(term),
        false,
        `${rel} should not display technical term "${term}"`
      );
    }
  }
});
