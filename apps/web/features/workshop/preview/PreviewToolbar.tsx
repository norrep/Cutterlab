"use client";

import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface PreviewToolbarProps {
  onRotate: () => void;
  onZoom: () => void;
  onReset: () => void;
}

function RotateIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden>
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
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden>
      <circle cx="7" cy="7" r="4.2" stroke="currentColor" strokeWidth="1.4" />
      <path d="M10.2 10.2 14 14" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      <path d="M7 5v4M5 7h4" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  );
}

function ResetIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden>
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

const CONTROLS = [
  { id: "rotate", label: "Pivoter", Icon: RotateIcon },
  { id: "zoom", label: "Zoom", Icon: ZoomIcon },
  { id: "reset", label: "Réinitialiser", Icon: ResetIcon },
] as const;

export function PreviewToolbar({ onRotate, onZoom, onReset }: PreviewToolbarProps) {
  const handlers = { rotate: onRotate, zoom: onZoom, reset: onReset };

  return (
    <div
      data-component="preview-controls"
      className="absolute bottom-6 left-1/2 z-10 flex -translate-x-1/2 gap-1 rounded-full border border-border/80 bg-surface/98 p-1.5 shadow-elevated backdrop-blur-md"
    >
      {CONTROLS.map(({ id, label, Icon }) => (
        <button
          key={id}
          type="button"
          data-preview-control={id}
          onClick={handlers[id]}
          className={cn(
            "flex items-center gap-2 rounded-full px-4 py-2.5 text-sm font-semibold text-foreground",
            ds.transition,
            "hover:bg-foreground/[0.06] active:bg-foreground/[0.09]",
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
