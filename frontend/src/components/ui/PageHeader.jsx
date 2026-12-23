import { Badge } from "./Badge";

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
  statusLabel,
  className = "",
}) {
  return (
    <header
      className={`border-b border-sand/80 pb-8 mb-10 flex flex-col gap-6 md:flex-row md:items-end md:justify-between ${className}`}
    >
      <div className="max-w-2xl">
        <div className="flex flex-wrap items-center gap-3">
          {eyebrow && (
            <p className="text-xs font-medium uppercase tracking-[0.2em] text-forest">
              {eyebrow}
            </p>
          )}
          {statusLabel && <Badge tone="neutral">{statusLabel}</Badge>}
        </div>
        <h1 className="mt-3 font-serif text-3xl sm:text-4xl lg:text-[2.75rem] font-normal tracking-tight text-charcoal leading-[1.12]">
          {title}
        </h1>
        {description && (
          <p className="mt-4 text-base text-charcoal-muted leading-relaxed">
            {description}
          </p>
        )}
      </div>
      {actions && (
        <div className="flex flex-wrap items-center gap-3 shrink-0">
          {actions}
        </div>
      )}
    </header>
  );
}
