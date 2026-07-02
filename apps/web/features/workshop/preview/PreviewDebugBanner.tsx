"use client";

import type { PreviewLoadStatus } from "@/features/workshop/preview/preview-config";

interface PreviewDebugBannerProps {
  status: PreviewLoadStatus;
  detail?: string;
}

const STATUS_LABELS: Record<PreviewLoadStatus, string> = {
  loading: "Chargement du modèle STL…",
  "loaded-stl": "",
  "loaded-fallback": "STL indisponible — géométrie mock affichée",
  error: "Erreur de chargement STL",
};

export function PreviewDebugBanner({ status, detail }: PreviewDebugBannerProps) {
  if (process.env.NODE_ENV !== "development") return null;

  const label = STATUS_LABELS[status];
  if (!label && status !== "error") return null;

  return (
    <div
      data-preview-debug
      className="pointer-events-none absolute left-3 top-3 z-20 max-w-[min(100%-1.5rem,280px)] rounded-md border border-border/80 bg-surface/95 px-3 py-2 text-xs leading-snug text-foreground shadow-card backdrop-blur-sm"
    >
      <p className="font-medium">{label || STATUS_LABELS.error}</p>
      {detail ? <p className="mt-1 text-foreground/55">{detail}</p> : null}
    </div>
  );
}
