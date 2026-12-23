import { Button } from "./Button";

export function ErrorState({
  title = "Something went wrong",
  message = "An unexpected error occurred. Please try again.",
  onRetry,
  retryLabel = "Try again",
  className = "",
}) {
  return (
    <div
      role="alert"
      className={`rounded-2xl border border-rose-200 bg-rose-50/70 px-6 py-10 text-center ${className}`}
    >
      <p className="text-xs font-medium uppercase tracking-[0.2em] text-rose-800">
        Error
      </p>
      <h2 className="mt-2 font-serif text-xl sm:text-2xl font-normal text-charcoal">
        {title}
      </h2>
      <p className="mt-2.5 text-sm text-rose-900 max-w-lg mx-auto leading-relaxed">
        {message}
      </p>
      {onRetry && (
        <div className="mt-6">
          <Button variant="secondary" size="sm" onClick={onRetry}>
            {retryLabel}
          </Button>
        </div>
      )}
    </div>
  );
}
