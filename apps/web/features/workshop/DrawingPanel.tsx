"use client";

import Link from "next/link";
import { CardTitle } from "@/components/ui/Typography";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";
import { DrawingCorrectionPanel } from "@/features/workshop/DrawingCorrectionPanel";
import { shouldOfferDrawingCorrection } from "@/features/import/resolve-import-pipeline";
import type { ImportDetectionSnapshot, ImportUxStep } from "@/features/import/import-step-types";
import type { WorkshopCleaningSettings } from "@/features/workshop/import-workshop-drawing";
import type { CleaningSettingsChangeOptions } from "@/features/workshop/useWorkshopDraft";
import type { WorkshopImportStatus } from "@/features/workshop/workshop-types";

const PANEL_FADE = "transition-opacity duration-200 ease-out";

interface DrawingPanelProps {
  analysisReady: boolean;
  importStatus: WorkshopImportStatus;
  importError: string | null;
  detectedContourUrl: string | null;
  correctionOpen: boolean;
  importStep: ImportUxStep;
  importDetection: ImportDetectionSnapshot | null;
  sourceType: "svg" | "image" | null;
  sourcePreviewUrl: string | null;
  cleaning: WorkshopCleaningSettings;
  pipelineError: string | null;
  contourRefining: boolean;
  onOpenCorrection: () => void;
  onCloseCorrection: () => void;
  onOpenCropAdjust?: () => void;
  onReplaceDrawing: () => void;
  onCleaningChange: (
    cleaning: WorkshopCleaningSettings,
    options?: CleaningSettingsChangeOptions,
  ) => void;
  onRetryCleaning: () => void;
  onRevertCleaning: () => void;
}

function DrawingThumbnail({
  detectedContourUrl,
  importStatus,
  contourRefining,
}: {
  detectedContourUrl: string | null;
  importStatus: WorkshopImportStatus;
  contourRefining: boolean;
}) {
  const showInitialLoader =
    importStatus === "uploading" ||
    importStatus === "analyzing" ||
    (importStatus !== "ready" && importStatus !== "error" && !detectedContourUrl);

  if (importStatus === "error") {
    return (
      <div className="flex h-full w-full flex-col items-center justify-center gap-2 px-4 text-center text-sm text-foreground/55">
        <span className="text-lg opacity-60" aria-hidden>
          ⚠
        </span>
        <span>Import impossible</span>
      </div>
    );
  }

  if (showInitialLoader) {
    return (
      <div className="flex h-full w-full flex-col items-center justify-center gap-2 text-sm text-foreground/55">
        <div className="h-8 w-8 animate-pulse rounded-full bg-accent-lime/15" aria-hidden />
        <span>{importStatus === "uploading" ? "Envoi…" : "Analyse du dessin…"}</span>
      </div>
    );
  }

  if (detectedContourUrl) {
    return (
      <>
        {/* eslint-disable-next-line @next/next/no-img-element -- SVG dynamique session Atelier */}
        <img
          src={detectedContourUrl}
          alt="Contour détecté par Cutterlab"
          data-contour-refining={contourRefining ? "true" : "false"}
          className={cn(
            "h-full max-h-36 w-full max-w-36 object-contain",
            contourRefining && "workshop-contour-pulse",
          )}
        />
      </>
    );
  }

  return (
    <svg viewBox="0 0 64 64" className="h-full max-h-36 w-full max-w-36 opacity-35" aria-hidden>
      <path
        d="M18 46 Q32 18 46 46 Q38 40 32 46 Q26 40 18 46"
        fill="none"
        stroke="#1A1A1A"
        strokeWidth="2"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function DrawingPanel({
  analysisReady,
  importStatus,
  importError,
  detectedContourUrl,
  correctionOpen,
  importStep,
  importDetection,
  sourceType,
  sourcePreviewUrl,
  cleaning,
  pipelineError,
  contourRefining,
  onOpenCorrection,
  onCloseCorrection,
  onOpenCropAdjust,
  onReplaceDrawing,
  onCleaningChange,
  onRetryCleaning,
  onRevertCleaning,
}: DrawingPanelProps) {
  const showAnalysisError = importStatus === "error";
  const correctionActive = correctionOpen && analysisReady;
  const cropStepActive = importStep === "crop" && sourceType === "image";
  const offerCorrection = shouldOfferDrawingCorrection(sourceType, importStep);
  const panelTitle = correctionActive
    ? "Ajuster le dessin"
    : cropStepActive
      ? "Vérifiez le dessin détecté"
      : importStatus === "analyzing" || importStatus === "uploading"
        ? "Analyse du dessin…"
        : "Votre dessin";

  return (
    <aside data-component="drawing-panel" className={cn("flex flex-col", ds.spacing.stackMd)}>
      <Link
        href="/"
        className={cn(
          "inline-flex items-center gap-2 text-sm text-foreground/60",
          ds.transition,
          "hover:text-foreground",
        )}
      >
        <span aria-hidden>←</span>
        Retour à l&apos;accueil
      </Link>

      <div className={ds.spacing.stackMd}>
        <CardTitle as="h2">{panelTitle}</CardTitle>
        {importDetection?.reason && !correctionActive && !cropStepActive ? (
          <p className="text-sm text-foreground/55">{importDetection.reason}</p>
        ) : null}

        <div className="relative">
          <div
            data-drawing-thumbnail
            className={cn(
              PANEL_FADE,
              correctionActive
                ? "pointer-events-none absolute inset-x-0 top-0 opacity-0"
                : "relative opacity-100",
            )}
            aria-hidden={correctionActive}
          >
            <div className="flex aspect-[4/3] w-full items-center justify-center overflow-hidden rounded-card border border-border bg-gradient-to-br from-cream to-clay p-6">
              <DrawingThumbnail
                detectedContourUrl={detectedContourUrl}
                importStatus={importStatus}
                contourRefining={contourRefining}
              />
            </div>
          </div>

          <div
            data-drawing-correction
            className={cn(
              PANEL_FADE,
              correctionActive
                ? "relative opacity-100"
                : "pointer-events-none absolute inset-x-0 top-0 opacity-0",
            )}
            aria-hidden={!correctionActive}
          >
            <DrawingCorrectionPanel
              cleaning={cleaning}
              pipelineError={pipelineError}
              sourceType={sourceType}
              onOpenCropAdjust={onOpenCropAdjust}
              onCleaningChange={onCleaningChange}
              onRetry={onRetryCleaning}
              onRevert={onRevertCleaning}
            />
            <button
              type="button"
              onClick={onCloseCorrection}
              className={cn(
                "mt-3 inline-flex w-full items-center justify-center gap-2 rounded-button border border-border/60 py-2.5 text-sm font-medium text-foreground/75",
                ds.transition,
                "hover:border-foreground/20 hover:text-foreground",
              )}
            >
              <span aria-hidden>✓</span>
              Terminer les ajustements
            </button>
          </div>
        </div>

        {showAnalysisError ? (
          <SurfaceCard
            data-component="drawing-analysis"
            data-analysis-status="error"
            className={ds.spacing.stackSm}
          >
            <p className="text-sm font-semibold text-foreground">
              {importError?.toLowerCase().includes("nervure")
                ? "Préparation impossible"
                : "Analyse impossible"}
            </p>
            <p className="text-sm text-foreground/75">
              {importError ??
                "Ce fichier n'a pas produit de contour utilisable. Essayez un SVG ou une photo plus contrastée."}
            </p>
          </SurfaceCard>
        ) : null}

        {!correctionActive && !cropStepActive ? (
          <div data-drawing-actions className="divide-y divide-border/60">
            {offerCorrection ? (
              <button
                type="button"
                data-drawing-correction-trigger
                aria-expanded={false}
                aria-label="Ajuster le dessin — nettoyer et lisser"
                onClick={onOpenCorrection}
                disabled={importStatus === "analyzing" || importStatus === "uploading"}
                className={cn(
                  "group flex w-full items-center gap-3.5 py-4 text-left",
                  ds.transition,
                  "hover:bg-background/50",
                  (importStatus === "analyzing" || importStatus === "uploading") &&
                    "pointer-events-none opacity-50",
                )}
              >
                <span className="w-7 shrink-0 text-center text-lg leading-none opacity-85" aria-hidden>
                  ✏️
                </span>
                <span className="min-w-0 flex-1 space-y-0.5">
                  <span className="block text-sm font-medium text-foreground">Ajuster le dessin</span>
                  <span className={ds.text.caption}>Nettoyer · Lisser le contour</span>
                </span>
                <span
                  className={cn(
                    "shrink-0 text-lg text-foreground/25",
                    ds.transition,
                    "group-hover:text-foreground/45",
                  )}
                  aria-hidden
                >
                  ›
                </span>
              </button>
            ) : null}

            <button
              type="button"
              data-drawing-replace
              onClick={onReplaceDrawing}
              className={cn(
                "group flex w-full items-center gap-3.5 py-4 text-left",
                ds.transition,
                "hover:bg-background/50",
              )}
            >
              <span className="w-7 shrink-0 text-center text-lg leading-none opacity-85" aria-hidden>
                ↺
              </span>
              <span className="min-w-0 flex-1 space-y-0.5">
                <span className="block text-sm font-medium text-foreground">
                  Importer un autre dessin
                </span>
                <span className={ds.text.caption}>Choisir un nouveau fichier</span>
              </span>
              <span
                className={cn(
                  "shrink-0 text-lg text-foreground/25",
                  ds.transition,
                  "group-hover:text-foreground/45",
                )}
                aria-hidden
              >
                ›
              </span>
            </button>
          </div>
        ) : null}
      </div>

      {!correctionActive && !cropStepActive ? (
        <div data-component="workshop-help" className={cn("space-y-1", ds.text.caption)}>
          <p className="text-foreground/50">Besoin d&apos;aide ?</p>
          <p className="text-foreground/40">
            Chaque dessin est vérifié par notre équipe avant fabrication.
          </p>
        </div>
      ) : null}
    </aside>
  );
}
