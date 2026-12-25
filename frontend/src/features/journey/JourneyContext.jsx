import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { Navigate, useLocation } from "react-router-dom";
import {
  SAMPLE_GARMENT_DRAFT,
  SAMPLE_PROFILE,
  applyConfirmedReference,
  applyProfileChangeInvalidation,
  clearJourneyStorage,
  computeProfileFingerprint,
  createInitialJourneyState,
  getActiveProfileObject,
  getStageUnlockStatus,
  hasJourneyProgress,
  isProfileStageComplete,
  loadJourneyFromStorage,
  resolveGuardedRoute,
  saveJourneyToStorage,
} from "./journeyStore";

const JourneyContext = createContext(null);

export function JourneyProvider({ children }) {
  const [journey, setJourney] = useState(() => loadJourneyFromStorage());
  const [storageWarning, setStorageWarning] = useState("");

  // Person photo for optional virtual try-on stays strictly in React memory.
  const [personPhoto, setPersonPhoto] = useState({
    file: null,
    consent: false,
  });

  const persistState = useCallback((nextState) => {
    const res = saveJourneyToStorage(nextState);
    if (res.warning) {
      setStorageWarning(res.warning);
    } else {
      setStorageWarning("");
    }
  }, []);

  const updateJourney = useCallback(
    (updater) => {
      setJourney((prev) => {
        const next = typeof updater === "function" ? updater(prev) : updater;
        persistState(next);
        return next;
      });
    },
    [persistState]
  );

  const activeProfile = useMemo(
    () => getActiveProfileObject(journey),
    [journey]
  );

  const unlockStatus = useMemo(
    () => getStageUnlockStatus(journey),
    [journey]
  );

  const hasProgress = useMemo(
    () => hasJourneyProgress(journey),
    [journey]
  );

  const setGarmentDraft = useCallback(
    (draft) => {
      updateJourney((prev) => ({
        ...prev,
        garmentDraft: draft,
      }));
    },
    [updateJourney]
  );

  const confirmReference = useCallback(
    (nextRef) => {
      updateJourney((prev) => applyConfirmedReference(prev, nextRef));
    },
    [updateJourney]
  );

  const notifyProfileUpdated = useCallback(
    (nextProfile) => {
      updateJourney((prev) => applyProfileChangeInvalidation(prev, nextProfile));
    },
    [updateJourney]
  );

  const setSelectedIds = useCallback(
    (idsOrUpdater) => {
      updateJourney((prev) => {
        const nextIds =
          typeof idsOrUpdater === "function"
            ? idsOrUpdater(prev.selectedIds || [])
            : idsOrUpdater;
        const cleaned = Array.from(new Set(nextIds)).slice(0, 3);
        const keepFinal =
          prev.finalChoice && cleaned.includes(prev.finalChoice.id)
            ? prev.finalChoice
            : null;
        return {
          ...prev,
          selectedIds: cleaned,
          finalChoice: keepFinal,
        };
      });
    },
    [updateJourney]
  );

  const setFinalChoice = useCallback(
    (choiceItem) => {
      updateJourney((prev) => ({
        ...prev,
        finalChoice: choiceItem,
      }));
    },
    [updateJourney]
  );

  const dismissInvalidationNotice = useCallback(() => {
    updateJourney((prev) => ({
      ...prev,
      invalidationNotice: "",
    }));
  }, [updateJourney]);

  const startSampleJourney = useCallback(() => {
    const sampleFp = computeProfileFingerprint(SAMPLE_PROFILE);
    const next = {
      ...createInitialJourneyState(),
      sampleMode: true,
      sampleProfile: SAMPLE_PROFILE,
      garmentDraft: SAMPLE_GARMENT_DRAFT,
      profileFingerprint: sampleFp,
    };
    setPersonPhoto({ file: null, consent: false });
    setJourney(next);
    persistState(next);
  }, [persistState]);

  const resetJourney = useCallback(() => {
    const fresh = clearJourneyStorage();
    setPersonPhoto({ file: null, consent: false });
    setStorageWarning("");
    setJourney(fresh);
  }, []);

  // Ensure profileFingerprint is initialized when a saved profile already exists.
  useEffect(() => {
    if (!journey.profileFingerprint && isProfileStageComplete(journey)) {
      const fp = computeProfileFingerprint(activeProfile);
      updateJourney((prev) => ({ ...prev, profileFingerprint: fp }));
    }
  }, [journey, activeProfile, updateJourney]);

  const value = useMemo(
    () => ({
      journey,
      activeProfile,
      unlockStatus,
      hasProgress,
      storageWarning,
      personPhoto,
      setPersonPhoto,
      setGarmentDraft,
      confirmReference,
      notifyProfileUpdated,
      setSelectedIds,
      setFinalChoice,
      dismissInvalidationNotice,
      startSampleJourney,
      resetJourney,
    }),
    [
      journey,
      activeProfile,
      unlockStatus,
      hasProgress,
      storageWarning,
      personPhoto,
      setGarmentDraft,
      confirmReference,
      notifyProfileUpdated,
      setSelectedIds,
      setFinalChoice,
      dismissInvalidationNotice,
      startSampleJourney,
      resetJourney,
    ]
  );

  return (
    <JourneyContext.Provider value={value}>{children}</JourneyContext.Provider>
  );
}

export function useJourney() {
  const ctx = useContext(JourneyContext);
  if (!ctx) {
    throw new Error("useJourney must be used within a JourneyProvider.");
  }
  return ctx;
}

export function JourneyGuard({ children }) {
  const { journey } = useJourney();
  const location = useLocation();
  const redirectTo = resolveGuardedRoute(location.pathname, journey);
  if (redirectTo) {
    return <Navigate to={redirectTo} replace />;
  }
  return children;
}
