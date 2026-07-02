import type { ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

type ImportZoneTone = "calm" | "expressive";

interface ImportZoneProps {
  onActivate: () => void;
  title: ReactNode;
  hint: ReactNode;
  formats?: string;
  ctaLabel?: ReactNode;
  size?: "default" | "hero";
  tone?: ImportZoneTone;
  className?: string;
  "aria-label"?: string;
}

const sizeClasses = {
  default: "min-h-[200px] px-6 py-12",
  hero: "min-h-[var(--cl-import-hero-min-height)] px-8 py-12 md:min-h-[360px] md:py-16",
};

const toneClasses: Record<ImportZoneTone, string> = {
  calm: cn(
    "border-2 border-dashed border-border bg-surface shadow-card",
    "hover:border-accent-lime/35 hover:bg-background",
  ),
  expressive: cn(
    "border-2 border-dashed border-accent-lime/40 bg-surface shadow-elevated",
    "hover:border-accent-lime hover:bg-background",
  ),
};

export function ImportZone({
  onActivate,
  title,
  hint,
  formats,
  ctaLabel,
  size = "default",
  tone = "calm",
  className = "",
  "aria-label": ariaLabel,
}: ImportZoneProps) {
  const isExpressive = tone === "expressive";

  return (
    <button
      type="button"
      data-component="import-zone"
      data-size={size}
      data-tone={tone}
      onClick={onActivate}
      aria-label={ariaLabel}
      className={cn(
        "group relative flex w-full flex-col items-center justify-center overflow-hidden rounded-card text-center",
        ds.transition,
        ds.focusRing,
        toneClasses[tone],
        sizeClasses[size],
        className,
      )}
    >
      <div
        className={cn("pointer-events-none absolute inset-0", isExpressive ? "opacity-70" : "opacity-50")}
        aria-hidden
        style={{
          backgroundImage: isExpressive
            ? `radial-gradient(circle at 18% 28%, rgba(197,239,0,0.12) 0%, transparent 42%), radial-gradient(circle at 82% 72%, rgba(237,230,220,0.55) 0%, transparent 52%)`
            : `radial-gradient(circle at 20% 30%, rgba(197,239,0,0.05) 0%, transparent 45%), radial-gradient(circle at 80% 70%, rgba(237,230,220,0.35) 0%, transparent 50%)`,
        }}
      />
      <div className="relative flex flex-col items-center">
        <span
          className={cn(
            "mb-5 flex h-16 w-16 items-center justify-center rounded-full border text-2xl text-foreground md:h-[4.5rem] md:w-[4.5rem]",
            ds.transition,
            isExpressive
              ? "border-accent-lime/35 bg-accent-lime/10 group-hover:scale-105 group-hover:border-accent-lime/50"
              : "border-border bg-background group-hover:border-accent-lime/30 group-hover:bg-accent-lime/8",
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
              "mt-8 inline-flex items-center gap-2 rounded-button px-8 py-4 text-sm font-semibold shadow-elevated",
              ds.transition,
              isExpressive
                ? "border border-accent-lime/50 bg-accent-lime text-foreground group-hover:border-accent-lime group-hover:bg-accent-lime-hover group-hover:shadow-[0_6px_20px_rgba(197,239,0,0.22)]"
                : "bg-foreground text-surface group-hover:bg-foreground/90",
            )}
          >
            {ctaLabel}
          </span>
        ) : null}
      </div>
    </button>
  );
}
