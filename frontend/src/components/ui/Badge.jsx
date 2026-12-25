const TONE_CLASSES = {
  neutral: "bg-sand-light text-charcoal border-sand",
  accent: "bg-forest/10 text-forest border-forest/25",
  solid: "bg-forest text-ivory border-forest",
  success: "bg-emerald-50 text-emerald-900 border-emerald-200",
  warning: "bg-amber-50 text-amber-900 border-amber-200",
  danger: "bg-rose-50 text-rose-900 border-rose-200",
};

export function Badge({
  children,
  tone = "neutral",
  swingTag = false,
  className = "",
}) {
  const toneClass = TONE_CLASSES[tone] || TONE_CLASSES.neutral;

  if (swingTag) {
    return (
      <span className={`swing-tag ${toneClass} ${className}`}>
        {children}
      </span>
    );
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium tracking-[0.01em] ${toneClass} ${className}`}
    >
      {children}
    </span>
  );
}
