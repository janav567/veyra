import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ROUTES } from "../../config/navigation";
import { useJourney } from "../../features/journey/JourneyContext";

export function Navbar() {
  const navigate = useNavigate();
  const { hasProgress, resetJourney } = useJourney();
  const [confirmReset, setConfirmReset] = useState(false);

  function handleConfirmStartOver() {
    resetJourney();
    setConfirmReset(false);
    navigate(ROUTES.home);
  }

  return (
    <header className="sticky top-0 z-40 border-b border-sand/80 bg-ivory/95 backdrop-blur-sm">
      <div className="mx-auto flex min-h-16 max-w-7xl flex-wrap items-center justify-between gap-3 px-5 py-2.5 sm:px-8 lg:px-10">
        <Link
          to={ROUTES.home}
          className="flex flex-col leading-none group shrink-0"
          aria-label="VEYRA home"
        >
          <span className="font-serif text-xl sm:text-[1.35rem] tracking-[0.22em] text-charcoal group-hover:text-forest transition-colors">
            VEYRA
          </span>
          <span className="mt-0.5 text-[10px] tracking-wide text-charcoal-muted">
            Fashion Without Barriers
          </span>
        </Link>

        {hasProgress && (
          <div className="flex items-center gap-2 shrink-0">
            {!confirmReset ? (
              <button
                type="button"
                onClick={() => setConfirmReset(true)}
                className="min-h-[44px] rounded-full border border-sand bg-surface px-4 py-2 text-xs font-medium text-charcoal hover:border-forest hover:text-forest transition-colors cursor-pointer"
              >
                Start over
              </button>
            ) : (
              <div
                role="group"
                aria-label="Confirm starting over"
                className="flex flex-wrap items-center gap-2 rounded-2xl border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs"
              >
                <span className="font-medium text-amber-950">
                  Reset journey?
                </span>
                <button
                  type="button"
                  onClick={handleConfirmStartOver}
                  className="min-h-[36px] rounded-full bg-forest px-3 py-1 font-medium text-ivory hover:bg-forest-hover cursor-pointer"
                >
                  Confirm
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmReset(false)}
                  className="min-h-[36px] rounded-full border border-sand bg-surface px-3 py-1 font-medium text-charcoal hover:border-forest cursor-pointer"
                >
                  Cancel
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </header>
  );
}
