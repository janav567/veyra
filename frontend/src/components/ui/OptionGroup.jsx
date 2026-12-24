import { useId } from "react";

/**
 * One-handed friendly, keyboard-accessible radio option group.
 * Uses native radio inputs inside large (>= 48px) clickable labels so
 * Tab, Space, and Arrow keys work cleanly out of the box.
 */
export function OptionGroup({
  legend,
  description,
  name,
  options,
  value,
  onChange,
  badge,
  disabled = false,
  columnsClass = "grid-cols-1 sm:grid-cols-3",
}) {
  const groupId = useId();
  const fieldName = name || groupId;

  return (
    <fieldset disabled={disabled} className="space-y-3 disabled:opacity-60">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <legend className="text-base font-medium text-charcoal">{legend}</legend>
        {badge}
      </div>
      {description && (
        <p className="text-sm text-charcoal-muted leading-relaxed">
          {description}
        </p>
      )}
      <div className={`grid gap-2.5 ${columnsClass}`}>
        {options.map((opt) => {
          const isSelected = Object.is(value, opt.value);
          const inputId = `${groupId}-${String(opt.value)}`;
          return (
            <label
              key={String(opt.value)}
              htmlFor={inputId}
              className={`relative flex min-h-[52px] cursor-pointer items-center justify-center rounded-xl border px-4 py-3 text-center text-sm font-medium transition-colors duration-150 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-forest ${
                isSelected
                  ? "border-forest bg-forest text-ivory"
                  : "border-sand bg-surface text-charcoal hover:border-forest/70 hover:bg-ivory"
              } ${disabled ? "cursor-not-allowed" : ""}`}
            >
              <input
                id={inputId}
                type="radio"
                name={fieldName}
                value={String(opt.value)}
                checked={isSelected}
                onChange={() => onChange(opt.value)}
                disabled={disabled}
                className="sr-only"
              />
              <span>{opt.label}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
