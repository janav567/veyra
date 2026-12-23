import { useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import {
  PRIMARY_NAV_LINKS,
  ROUTES,
  UTILITY_NAV_LINKS,
} from "../../config/navigation";
import { CloseIcon, MenuIcon } from "../ui/Icons";

function navLinkClass({ isActive }) {
  return [
    "text-sm tracking-wide transition-colors duration-150 whitespace-nowrap py-1 border-b",
    isActive
      ? "text-forest border-forest font-medium"
      : "text-charcoal-muted border-transparent hover:text-charcoal hover:border-sand",
  ].join(" ");
}

function mobileNavLinkClass({ isActive }) {
  return [
    "block rounded-xl px-4 py-2.5 text-sm tracking-wide transition-colors duration-150",
    isActive
      ? "bg-forest text-ivory font-medium"
      : "text-charcoal hover:bg-sand-light hover:text-forest",
  ].join(" ");
}

export function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();

  useEffect(() => {
    setMenuOpen(false);
  }, [pathname]);

  useEffect(() => {
    function handleKeyDown(event) {
      if (event.key === "Escape") {
        setMenuOpen(false);
      }
    }
    if (menuOpen) {
      window.addEventListener("keydown", handleKeyDown);
      return () => window.removeEventListener("keydown", handleKeyDown);
    }
  }, [menuOpen]);

  return (
    <header className="sticky top-0 z-40 border-b border-sand/80 bg-ivory/95 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-5 sm:px-8 lg:px-10">
        <Link
          to={ROUTES.home}
          className="flex flex-col leading-none group shrink-0"
          aria-label="VEYRA home"
        >
          <span className="font-serif text-xl sm:text-[1.35rem] tracking-[0.22em] text-charcoal group-hover:text-forest transition-colors">
            VEYRA
          </span>
          <span className="mt-0.5 text-[9px] uppercase tracking-[0.22em] text-charcoal-muted">
            Fashion Without Barriers
          </span>
        </Link>

        <nav
          aria-label="Primary navigation"
          className="hidden lg:flex items-center gap-7"
        >
          {PRIMARY_NAV_LINKS.map((item) => (
            <NavLink key={item.to} to={item.to} className={navLinkClass}>
              {item.label}
            </NavLink>
          ))}
        </nav>

        <nav
          aria-label="Personal tools navigation"
          className="hidden lg:flex items-center gap-5 border-l border-sand pl-6"
        >
          {UTILITY_NAV_LINKS.map((item) => (
            <NavLink key={item.to} to={item.to} className={navLinkClass}>
              {item.label}
            </NavLink>
          ))}
        </nav>

        <button
          type="button"
          className="inline-flex lg:hidden items-center justify-center rounded-full border border-sand bg-surface p-2 text-charcoal hover:border-forest hover:text-forest transition-colors"
          aria-expanded={menuOpen}
          aria-controls="mobile-nav-panel"
          aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
          onClick={() => setMenuOpen((prev) => !prev)}
        >
          {menuOpen ? <CloseIcon /> : <MenuIcon />}
        </button>
      </div>

      {menuOpen && (
        <div
          id="mobile-nav-panel"
          className="lg:hidden border-t border-sand/80 bg-ivory"
        >
          <nav
            aria-label="Mobile navigation"
            className="mx-auto max-w-7xl px-5 py-5 space-y-5 sm:px-8"
          >
            <div>
              <p className="px-4 pb-2 text-[11px] font-medium uppercase tracking-[0.2em] text-charcoal-muted">
                Explore
              </p>
              <div className="space-y-1">
                {PRIMARY_NAV_LINKS.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={mobileNavLinkClass}
                  >
                    {item.label}
                  </NavLink>
                ))}
              </div>
            </div>

            <div className="border-t border-sand/80 pt-4">
              <p className="px-4 pb-2 text-[11px] font-medium uppercase tracking-[0.2em] text-charcoal-muted">
                Studio &amp; Account
              </p>
              <div className="space-y-1">
                {UTILITY_NAV_LINKS.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={mobileNavLinkClass}
                  >
                    {item.label}
                  </NavLink>
                ))}
                <NavLink to={ROUTES.status} className={mobileNavLinkClass}>
                  System Status
                </NavLink>
              </div>
            </div>
          </nav>
        </div>
      )}
    </header>
  );
}
