export function LoadingState({
  label = "Loading content…",
  description,
  className = "",
}) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={`rounded-2xl border border-sand/80 bg-surface px-6 py-12 text-center ${className}`}
    >
      <div
        aria-hidden="true"
        className="mx-auto h-7 w-7 animate-spin rounded-full border-2 border-sand border-t-forest"
      />
      <p className="mt-4 text-sm font-medium text-charcoal">{label}</p>
      {description && (
        <p className="mt-1.5 text-sm text-charcoal-muted max-w-md mx-auto">
          {description}
        </p>
      )}
    </div>
  );
}
