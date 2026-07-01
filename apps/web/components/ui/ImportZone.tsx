import type { ReactNode } from "react";

interface ImportZoneProps {
  onActivate: () => void;
  title: ReactNode;
  hint: ReactNode;
  formats?: string;
  ctaLabel?: ReactNode;
  size?: "default" | "hero";
  className?: string;
  "aria-label"?: string;
}

const sizeClasses = {
  default: "min-h-[200px] px-6 py-12",
  hero: "min-h-[var(--cl-import-hero-min-height)] px-8 py-12 md:min-h-[360px] md:py-16",
};

export function ImportZone({
  onActivate,
  title,
  hint,
  formats,
  ctaLabel,
  size = "default",
  className = "",
  "aria-label": ariaLabel,
}: ImportZoneProps) {
  return (
    <button
      type="button"
      data-component="import-zone"
      data-size={size}
      onClick={onActivate}
      aria-label={ariaLabel}
      className={`group relative flex w-full flex-col items-center justify-center overflow-hidden rounded-card border-2 border-dashed border-accent-lime/35 bg-surface text-center shadow-elevated transition-all hover:border-accent-lime hover:bg-background focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-lime ${sizeClasses[size]} ${className}`}
    >
      <div
        className="pointer-events-none absolute inset-0 opacity-60"
        aria-hidden
        style={{
          backgroundImage: `radial-gradient(circle at 20% 30%, rgba(197,239,0,0.08) 0%, transparent 45%), radial-gradient(circle at 80% 70%, rgba(237,230,220,0.5) 0%, transparent 50%)`,
        }}
      />
      <div className="relative flex flex-col items-center">
        <span className="mb-5 flex h-16 w-16 items-center justify-center rounded-full border border-accent-lime/30 bg-accent-lime/10 text-2xl text-foreground transition-transform group-hover:scale-105 md:h-[4.5rem] md:w-[4.5rem]">
          ↑
        </span>
        <span className="text-lg font-medium text-foreground md:text-xl">{title}</span>
        <span className="mt-3 max-w-md text-sm leading-relaxed text-muted md:text-base">
          {hint}
        </span>
        {formats ? (
          <span className="mt-4 text-xs font-medium uppercase tracking-widest text-muted">
            {formats}
          </span>
        ) : null}
        {ctaLabel ? (
          <span
            data-component="cta-pill"
            className="mt-8 inline-flex items-center gap-2 rounded-button border border-accent-lime/50 bg-accent-lime px-8 py-4 text-sm font-semibold text-foreground shadow-elevated transition-all group-hover:border-accent-lime group-hover:bg-accent-lime-hover group-hover:shadow-[0_6px_20px_rgba(197,239,0,0.25)]"
          >
            {ctaLabel}
          </span>
        ) : null}
      </div>
    </button>
  );
}
