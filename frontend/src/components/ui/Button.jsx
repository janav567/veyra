import { Link } from "react-router-dom";

const VARIANT_CLASSES = {
  primary:
    "bg-forest text-ivory hover:bg-forest-hover border border-forest",
  secondary:
    "bg-surface text-charcoal border border-sand hover:border-forest hover:text-forest",
  ghost:
    "bg-transparent text-charcoal border border-transparent hover:bg-sand-light hover:text-forest",
  outlineDark:
    "bg-transparent text-ivory border border-ivory/60 hover:bg-ivory hover:text-forest",
};

const SIZE_CLASSES = {
  sm: "px-3.5 py-2 text-xs tracking-wide",
  md: "px-5 py-2.5 text-sm tracking-wide",
  lg: "px-7 py-3.5 text-sm tracking-wide",
};

export function Button({
  children,
  to,
  href,
  variant = "primary",
  size = "md",
  className = "",
  type = "button",
  ...props
}) {
  const classes = [
    "inline-flex items-center justify-center gap-2 rounded-full font-medium transition-colors duration-150 cursor-pointer disabled:cursor-not-allowed disabled:opacity-50",
    VARIANT_CLASSES[variant] || VARIANT_CLASSES.primary,
    SIZE_CLASSES[size] || SIZE_CLASSES.md,
    className,
  ]
    .filter(Boolean)
    .join(" ");

  if (to) {
    return (
      <Link to={to} className={classes} {...props}>
        {children}
      </Link>
    );
  }

  if (href) {
    return (
      <a href={href} className={classes} {...props}>
        {children}
      </a>
    );
  }

  return (
    <button type={type} className={classes} {...props}>
      {children}
    </button>
  );
}
