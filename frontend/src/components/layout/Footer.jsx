import { Link } from "react-router-dom";
import { FOOTER_SECTIONS, ROUTES } from "../../config/navigation";

export function Footer() {
  const year = new Date().getFullYear();

  return (
    <footer className="border-t border-sand bg-surface mt-20">
      <div className="mx-auto max-w-7xl px-5 py-14 sm:px-8 lg:px-10">
        <div className="grid grid-cols-1 gap-10 md:grid-cols-12">
          <div className="md:col-span-5 space-y-4">
            <Link
              to={ROUTES.home}
              className="inline-block font-serif text-2xl tracking-[0.22em] text-charcoal hover:text-forest transition-colors"
            >
              VEYRA
            </Link>
            <p className="max-w-sm text-sm leading-relaxed text-charcoal-muted">
              Fashion Without Barriers. Connecting retail, resale, rental,
              adaptive clothing, and inclusive sizing through one circular
              fashion intelligence platform.
            </p>
            <p className="text-xs uppercase tracking-[0.18em] text-forest">
              HackTheFashion Global&apos;26 · Fashion for Everyone
            </p>
          </div>

          <div className="md:col-span-7 grid grid-cols-2 gap-8 sm:grid-cols-3">
            {FOOTER_SECTIONS.map((section) => (
              <div key={section.heading}>
                <h2 className="font-sans text-xs font-semibold uppercase tracking-[0.18em] text-charcoal">
                  {section.heading}
                </h2>
                <ul className="mt-4 space-y-2.5">
                  {section.links.map((link) => (
                    <li key={link.to}>
                      <Link
                        to={link.to}
                        className="text-sm text-charcoal-muted hover:text-forest transition-colors"
                      >
                        {link.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>

        <div className="mt-12 flex flex-col gap-3 border-t border-sand/80 pt-6 text-xs text-charcoal-muted sm:flex-row sm:items-center sm:justify-between">
          <p>&copy; {year} VEYRA. Built for HackTheFashion Global&apos;26.</p>
          <p>
            Platform framework (Task T2) — AI, try-on, and marketplace engines
            pending.
          </p>
        </div>
      </div>
    </footer>
  );
}
