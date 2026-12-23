import { Badge } from "./Badge";

export function EmptyState({
  icon,
  badge,
  title,
  description,
  action,
  className = "",
}) {
  return (
    <div
      className={`rounded-2xl border border-dashed border-sand bg-surface/80 px-6 py-12 text-center ${className}`}
    >
      {icon && (
        <div
          aria-hidden="true"
          className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-sand-light text-forest"
        >
          {icon}
        </div>
      )}
      {badge && (
        <div className="mb-3 flex justify-center">
          <Badge tone="neutral">{badge}</Badge>
        </div>
      )}
      <h2 className="font-serif text-xl sm:text-2xl font-normal text-charcoal">
        {title}
      </h2>
      {description && (
        <p className="mt-2.5 text-sm text-charcoal-muted max-w-lg mx-auto leading-relaxed">
          {description}
        </p>
      )}
      {action && (
        <div className="mt-6 flex flex-wrap justify-center gap-3">{action}</div>
      )}
    </div>
  );
}
