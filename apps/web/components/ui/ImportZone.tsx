import type { ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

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
      className={cn(
        "group relative flex w-full flex-col items-center justify-center overflow-hidden rounded-card border-2 border-dashed border-border bg-surface text-center shadow-card",
        ds.transition,
        ds.focusRing,
        "hover:border-accent-lime/35 hover:bg-background",
        sizeClasses[size],
        className,
      )}
    >
      <div
        className="pointer-events-none absolute inset-0 opacity-50"
        aria-hidden
        style={{
          backgroundImage: `radial-gradient(circle at 20% 30%, rgba(197,239,0,0.05) 0%, transparent 45%), radial-gradient(circle at 80% 70%, rgba(237,230,220,0.35) 0%, transparent 50%)`,
        }}
      />
      <div className="relative flex flex-col items-center">
        <span
          className={cn(
            "mb-5 flex h-16 w-16 items-center justify-center rounded-full border border-border bg-background text-2xl text-foreground md:h-[4.5rem] md:w-[4.5rem]",
            ds.transition,
            "group-hover:border-accent-lime/30 group-hover:bg-accent-lime/8",
          )}
        >
          ↑
        </span>
        <span className="text-lg font-medium text-foreground md:text-xl">{title}</span>
        <span className={cn("mt-3 max-w-md md:text-base", ds.text.body)}>{hint}</span>
        {formats ? (
          <span className={cn("mt-4", ds.text.overline)}>{formats}</span>
        ) : null}
        {ctaLabel ? (
          <span
            data-component="cta-pill"
            className={cn(
              "mt-8 inline-flex items-center gap-2 rounded-button bg-foreground px-8 py-4 text-sm font-semibold text-surface shadow-elevated",
              ds.transition,
              "group-hover:bg-foreground/90",
            )}
          >
            {ctaLabel}
          </span>
        ) : null}
      </div>
    </button>
  );
}
