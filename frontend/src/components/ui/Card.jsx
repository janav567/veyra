const PADDING_CLASSES = {
  none: "",
  sm: "p-4 sm:p-5",
  md: "p-6 sm:p-7",
  lg: "p-8 sm:p-10",
};

export function Card({
  children,
  className = "",
  padding = "md",
  interactive = false,
  as: Component = "div",
  ...props
}) {
  const classes = [
    "rounded-2xl border border-sand/80 bg-surface",
    PADDING_CLASSES[padding] ?? PADDING_CLASSES.md,
    interactive
      ? "transition-colors duration-150 hover:border-forest hover:bg-surface/95"
      : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <Component className={classes} {...props}>
      {children}
    </Component>
  );
}
