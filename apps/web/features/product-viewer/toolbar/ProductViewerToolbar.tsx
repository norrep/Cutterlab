"use client";

import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";
import { useViewerControls } from "@/features/product-viewer/hooks/useViewerControls";

function RotateIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden>
      <path
        d="M13.2 8A5.2 5.2 0 1 1 8 2.8"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      <path
        d="M8 1.2v2.4M8 1.2l1.6 1.6M8 1.2 6.4 2.8"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function ZoomIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden>
      <circle cx="7" cy="7" r="4.2" stroke="currentColor" strokeWidth="1.4" />
      <path d="M10.2 10.2 14 14" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      <path d="M7 5v4M5 7h4" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  );
}

function ResetIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden>
      <path
        d="M2.8 8A5.2 5.2 0 0 1 8 2.8c1.6 0 3 .7 4 1.8"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      <path
        d="M13.2 8A5.2 5.2 0 0 1 8 13.2c-1.6 0-3-.7-4-1.8"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      <path
        d="M2.8 5.6V2.8h2.8M13.2 10.4v2.8h-2.8"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

const ACTIONS = [
  { id: "rotate" as const, label: "Pivoter", Icon: RotateIcon },
  { id: "zoom" as const, label: "Zoom", Icon: ZoomIcon },
  { id: "reset" as const, label: "Réinitialiser", Icon: ResetIcon },
];

/** Toolbar hors canvas — n'intercepte jamais les événements souris du viewer. */
export function ProductViewerToolbar() {
  const { rotate, zoomIn, reset } = useViewerControls();
  const handlers = { rotate, zoom: zoomIn, reset };

  return (
    <div
      data-component="product-viewer-toolbar"
      className="mx-auto flex w-fit gap-0.5 rounded-full border border-border/40 bg-surface/70 p-0.5"
    >
      {ACTIONS.map(({ id, label, Icon }) => (
        <button
          key={id}
          type="button"
          data-viewer-control={id}
          onClick={handlers[id]}
          className={cn(
            "flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium text-foreground/70",
            ds.transition,
            "hover:bg-foreground/[0.04] hover:text-foreground/90",
            ds.focusRing,
          )}
        >
          <Icon />
          <span>{label}</span>
        </button>
      ))}
    </div>
  );
}
