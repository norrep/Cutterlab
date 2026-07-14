"use client";

import { useState } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";
import type { WorkshopImportStatus } from "@/features/workshop/workshop-types";

/** Marge interne — contour occupe ~85 % de la surface de travail. */
const STAGE_INSET = "7.5%";

interface CorrectionContourOverlayProps {
  open: boolean;
  detectedContourUrl: string | null;
  sourcePreviewUrl: string | null;
  sourceType: "svg" | "image" | null;
  importStatus: WorkshopImportStatus;
  contourRefining: boolean;
}

export function CorrectionContourOverlay({
  open,
  detectedContourUrl,
  sourcePreviewUrl,
  sourceType,
  importStatus,
  contourRefining,
}: CorrectionContourOverlayProps) {
  const [showSource, setShowSource] = useState(false);
  const isRaster = sourceType === "image";
  const isLoading =
    importStatus === "uploading" ||
    importStatus === "analyzing" ||
    (importStatus !== "ready" && !detectedContourUrl);

  return (
    <div
      data-component="correction-contour-overlay"
      aria-hidden={!open}
      className={cn(
        "absolute inset-0 z-20 flex min-h-0 flex-col transition-opacity duration-300 ease-out",
        open ? "pointer-events-auto opacity-100" : "pointer-events-none opacity-0",
      )}
    >
      <div
        className="absolute inset-0 bg-gradient-to-br from-cream/88 to-clay/82 backdrop-blur-[2px]"
        aria-hidden
      />

      <div className="relative flex shrink-0 items-start justify-between gap-4 px-5 pb-2 pt-4">
        <div className="space-y-0.5">
          <p className="text-sm font-medium text-foreground/90">Contour détecté</p>
          <p className="text-xs text-foreground/50">Aidez Cutterlab à lire votre dessin.</p>
        </div>
        {open && isRaster && sourcePreviewUrl ? (
          <button
            type="button"
            onClick={() => setShowSource((value) => !value)}
            className={cn(
              "shrink-0 rounded-button border px-3 py-1.5 text-xs font-medium",
              ds.transition,
              showSource
                ? "border-foreground/25 bg-surface/80 text-foreground"
                : "border-border/60 bg-surface/60 text-foreground/60 hover:border-foreground/20 hover:text-foreground",
            )}
          >
            {showSource ? "Masquer le source" : "Voir le dessin source"}
          </button>
        ) : null}
      </div>

      <div className="relative min-h-0 flex-1">
        {isLoading ? (
          <div className="flex h-full flex-col items-center justify-center gap-3 text-sm text-foreground/55">
            <div className="h-9 w-9 animate-pulse rounded-full bg-accent-lime/15" aria-hidden />
            <span>{importStatus === "uploading" ? "Envoi…" : "Analyse…"}</span>
          </div>
        ) : detectedContourUrl ? (
          <div
            data-correction-contour-stage
            className="absolute overflow-visible"
            style={{
              top: STAGE_INSET,
              right: STAGE_INSET,
              bottom: STAGE_INSET,
              left: STAGE_INSET,
            }}
          >
            {showSource && sourcePreviewUrl ? (
              /* eslint-disable-next-line @next/next/no-img-element -- preview session Atelier */
              <img
                src={sourcePreviewUrl}
                alt=""
                aria-hidden
                className="pointer-events-none absolute inset-0 h-full w-full object-contain object-center opacity-[0.2]"
              />
            ) : null}
            {/* eslint-disable-next-line @next/next/no-img-element -- SVG dynamique session Atelier */}
            <img
              src={detectedContourUrl}
              alt="Contour détecté — vérifiez recadrage, lissage et détails"
              data-contour-refining={contourRefining ? "true" : "false"}
              className={cn(
                "absolute inset-0 h-full w-full object-contain object-center",
                contourRefining && "workshop-contour-pulse",
              )}
            />
          </div>
        ) : (
          <p className="flex h-full items-center justify-center px-6 text-center text-sm text-foreground/50">
            Aucun contour détecté — ajustez le recadrage ou importez un autre dessin.
          </p>
        )}
      </div>
    </div>
  );
}
