"use client";

import { useMemo, useState } from "react";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { ProductViewer } from "@/features/product-viewer";
import { isProductionMeshStaticPipeline } from "@/features/product-viewer/state/preview-asset-context";
import { ViewerErrorBoundary } from "@/features/product-viewer/ViewerErrorBoundary";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import { VIEWER_SURFACE_GRADIENT } from "@/features/product-viewer/config/viewer-config";
import type { ToolChoiceId } from "@/features/home/mock-data";
import {
  AtelierCompanion,
  resolveAtelierCompanionBrief,
} from "@/features/workshop/atelier-companion";
import { CorrectionContourOverlay } from "@/features/workshop/CorrectionContourOverlay";
import { PreviewActivityProvider } from "@/features/workshop/preview-activity";
import { WorkshopToolCatalog } from "@/features/workshop/WorkshopToolCatalog";
import { isPublicPreviewUrl } from "@/features/workshop/workshop-preview-fixture";
import type {
  MaterialIntentId,
  WorkshopImportStatus,
  WorkshopPreviewPipelineStatus,
} from "@/features/workshop/workshop-types";
import { resolveWorkshopViewerOrientation } from "@/features/workshop/workshop-viewer-orientation";
import { materialProfileForIntent } from "@/features/workshop/use-case-material-profile";
import { cn } from "@/lib/cn";

interface PreviewViewportProps {
  hasDrawing: boolean;
  importStatus: WorkshopImportStatus;
  pipelineStatus: WorkshopPreviewPipelineStatus;
  previewStale: boolean;
  importError: string | null;
  preview: PreviewAssetView | null;
  previewRevision: number;
  materialIntent?: MaterialIntentId | null;
  toolType: ToolChoiceId;
  onToolSelect: (toolType: ToolChoiceId) => void;
  onPreviewRefined: (modelRevision: number) => void;
  correctionOpen?: boolean;
  detectedContourUrl?: string | null;
  sourcePreviewUrl?: string | null;
  sourceType?: "svg" | "image" | null;
  contourRefining?: boolean;
  heroReplayKey?: number;
  onHeroMomentComplete?: () => void;
}

type PreviewLoadState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "ready"; preview: PreviewAssetView }
  | { status: "error"; message: string };

function PreviewUnavailable({ message }: { message: string }) {
  return (
    <div
      data-preview-unavailable
      className="flex flex-1 flex-col items-center justify-center gap-3 px-8 text-center"
    >
      <span className="flex h-12 w-12 items-center justify-center rounded-full border border-dashed border-foreground/15 text-lg text-foreground/40">
        !
      </span>
      <p className="text-sm font-medium text-foreground/70">Aperçu 3D indisponible</p>
      <p className="max-w-xs text-xs text-foreground/45">{message}</p>
    </div>
  );
}

function validatePreviewManifest(data: PreviewAssetView): string | null {
  if (!data.modelUrl) return "Le manifest preview ne contient pas de modelUrl.";
  if (!isPublicPreviewUrl(data.modelUrl)) {
    return "URL de modèle invalide — attendu /preview/…";
  }
  return null;
}

export function PreviewViewport({
  hasDrawing,
  importStatus,
  pipelineStatus,
  previewStale,
  importError,
  preview,
  previewRevision,
  materialIntent,
  toolType,
  onToolSelect,
  onPreviewRefined,
  correctionOpen = false,
  detectedContourUrl = null,
  sourcePreviewUrl = null,
  sourceType = null,
  contourRefining = false,
  heroReplayKey = 0,
  onHeroMomentComplete,
}: PreviewViewportProps) {
  const loadState = useMemo((): PreviewLoadState => {
    if (!hasDrawing) return { status: "idle" };

    if (importStatus === "uploading" || importStatus === "analyzing") {
      return { status: "loading" };
    }

    if (importStatus === "error" && !preview) {
      return {
        status: "error",
        message:
          importError ??
          "Impossible d'analyser ce dessin. Essayez un autre fichier ou un SVG.",
      };
    }

    if (!preview) {
      return {
        status: "error",
        message: "Aucune preview disponible — importez un dessin pour commencer.",
      };
    }

    const validationError = validatePreviewManifest(preview);
    if (validationError) return { status: "error", message: validationError };
    return { status: "ready", preview };
  }, [hasDrawing, importError, importStatus, preview]);

  const companionBrief = useMemo(
    () =>
      correctionOpen
        ? null
        : resolveAtelierCompanionBrief(hasDrawing, importStatus, pipelineStatus, previewStale),
    [correctionOpen, hasDrawing, importStatus, pipelineStatus, previewStale],
  );

  const viewerFallback = (
    <PreviewUnavailable message="Impossible de charger le modèle 3D. Réessayez avec un autre dessin." />
  );

  const viewerInstanceKey = preview?.fixtureId ?? "workshop-preview";
  const productionMeshStatic =
    loadState.status === "ready" &&
    isProductionMeshStaticPipeline(loadState.preview);
  /** Hero désactivé pour production_mesh_static — mesh visible immédiatement. */
  const heroMomentEnabled = previewRevision >= 1 && !productionMeshStatic;

  const [devProductionMaterialMode, setDevProductionMaterialMode] = useState<
    "atelier_static" | "standard_raw"
  >("atelier_static");

  const viewerPreview = useMemo(() => {
    if (loadState.status !== "ready") return null;
    if (!productionMeshStatic || process.env.NODE_ENV !== "development") {
      return loadState.preview;
    }
    return {
      ...loadState.preview,
      workshopPreview: {
        ...loadState.preview.workshopPreview,
        devProductionMaterialMode,
      },
    };
  }, [devProductionMaterialMode, loadState, productionMeshStatic]);

  const workshopOrientation = useMemo(
    () =>
      loadState.status === "ready"
        ? resolveWorkshopViewerOrientation(loadState.preview.workshopPreview)
        : undefined,
    [loadState],
  );

  const resolvedContourUrl =
    detectedContourUrl ??
    (loadState.status === "ready"
      ? (loadState.preview.detectedContour?.svgUrl ?? null)
      : null);

  return (
    <div data-component="creation-space" className="flex min-w-0 flex-col gap-1.5">
      {hasDrawing ? (
        <WorkshopToolCatalog selected={toolType} onSelect={onToolSelect} />
      ) : null}
      <SurfaceCard
        data-component="preview-viewport"
        data-pipeline-status={pipelineStatus}
        data-preview-stale={previewStale ? "true" : "false"}
        data-correction-open={correctionOpen ? "true" : "false"}
        padding="none"
        className="flex min-h-[min(52vh,520px)] flex-1 flex-col overflow-hidden md:min-h-[min(56vh,560px)] lg:min-h-0 lg:aspect-[5/4] xl:aspect-[3/2]"
      >
      <div className="relative flex flex-1 flex-col" style={{ background: VIEWER_SURFACE_GRADIENT }}>
        {loadState.status === "idle" ? (
          <div
            data-preview-placeholder
            className="flex flex-1 flex-col items-center justify-center gap-4 px-8 text-center"
          >
            <span className="flex h-16 w-16 items-center justify-center rounded-full border border-dashed border-accent-lime/25 bg-accent-lime/8 text-2xl text-foreground/50">
              ◻
            </span>
            <p className="text-lg font-medium text-foreground">Votre outil en 3D</p>
            <p className="text-sm text-foreground/55">
              Importez un dessin depuis l&apos;accueil pour voir la preview de votre outil.
            </p>
          </div>
        ) : loadState.status === "loading" ? (
          <div data-preview-loading className="flex flex-1" aria-busy="true" />
        ) : loadState.status === "ready" ? (
          <PreviewActivityProvider pipelineStatus={pipelineStatus} previewStale={previewStale}>
            <ViewerErrorBoundary fallback={viewerFallback}>
              <ProductViewer
                key={viewerInstanceKey}
                preview={viewerPreview ?? loadState.preview}
                modelRevision={previewRevision}
                workshopOrientation={workshopOrientation}
                materialProfile={
                  materialIntent ? materialProfileForIntent(materialIntent) : undefined
                }
                heroMoment={heroMomentEnabled}
                heroReplayKey={heroReplayKey}
                heroContourPoints={loadState.preview.detectedContour?.points}
                correctionDecor={correctionOpen}
                onPreviewRefined={onPreviewRefined}
                onHeroMomentComplete={onHeroMomentComplete}
                className={cn("h-full")}
              />
            </ViewerErrorBoundary>
            <CorrectionContourOverlay
              open={correctionOpen}
              detectedContourUrl={resolvedContourUrl}
              sourcePreviewUrl={sourcePreviewUrl}
              sourceType={sourceType}
              importStatus={importStatus}
              contourRefining={contourRefining}
            />
          </PreviewActivityProvider>
        ) : (
          <PreviewUnavailable message={loadState.message} />
        )}
        <AtelierCompanion brief={companionBrief} />
        {productionMeshStatic && process.env.NODE_ENV === "development" ? (
          <div className="pointer-events-auto absolute bottom-3 left-3 z-20 rounded border border-amber-600/30 bg-background/90 px-3 py-2 text-xs shadow-sm backdrop-blur">
            <p className="mb-1 font-medium text-amber-800">Debug mesh production</p>
            <label className="flex items-center gap-2">
              Matériau
              <select
                className="rounded border border-foreground/20 bg-background px-2 py-0.5"
                value={devProductionMaterialMode}
                onChange={(e) =>
                  setDevProductionMaterialMode(
                    e.target.value as "atelier_static" | "standard_raw",
                  )
                }
              >
                <option value="atelier_static">Atelier statique (DoubleSide)</option>
                <option value="standard_raw">Standard brut (DoubleSide)</option>
              </select>
            </label>
            <p className="mt-1 text-foreground/50">
              Console : bloc <code>[production-mesh-debug]</code>
            </p>
          </div>
        ) : null}
      </div>
    </SurfaceCard>
    </div>
  );
}
