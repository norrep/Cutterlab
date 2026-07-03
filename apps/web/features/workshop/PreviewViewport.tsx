"use client";

import { useMemo } from "react";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { ProductViewer } from "@/features/product-viewer";
import { ViewerErrorBoundary } from "@/features/product-viewer/ViewerErrorBoundary";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import { VIEWER_SURFACE_GRADIENT } from "@/features/product-viewer/config/viewer-config";
import {
  isPublicPreviewUrl,
  WORKSHOP_SAMPLE_PREVIEW,
} from "@/features/workshop/workshop-preview-fixture";

import type { UseCaseId } from "@/features/workshop/workshop-types";
import { materialProfileForUseCase } from "@/features/workshop/use-case-material-profile";

interface PreviewViewportProps {
  hasDrawing: boolean;
  useCase?: UseCaseId | null;
}

type PreviewLoadState =
  | { status: "idle" }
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

export function PreviewViewport({ hasDrawing, useCase }: PreviewViewportProps) {
  const loadState = useMemo((): PreviewLoadState => {
    if (!hasDrawing) return { status: "idle" };
    const validationError = validatePreviewManifest(WORKSHOP_SAMPLE_PREVIEW);
    if (validationError) return { status: "error", message: validationError };
    return { status: "ready", preview: WORKSHOP_SAMPLE_PREVIEW };
  }, [hasDrawing]);

  const viewerFallback = (
    <PreviewUnavailable message="Impossible de charger le modèle 3D. Regénérez les assets preview ou réessayez." />
  );

  return (
    <SurfaceCard
      data-component="preview-viewport"
      padding="none"
      className="flex min-h-[380px] flex-col overflow-hidden md:min-h-[420px] lg:min-h-0 lg:aspect-[5/4] xl:aspect-[3/2]"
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
        ) : loadState.status === "ready" ? (
          <ViewerErrorBoundary fallback={viewerFallback}>
            <ProductViewer
              preview={loadState.preview}
              materialProfile={useCase ? materialProfileForUseCase(useCase) : undefined}
              heroMoment
              className="h-full"
            />
          </ViewerErrorBoundary>
        ) : (
          <PreviewUnavailable message={loadState.message} />
        )}
      </div>
    </SurfaceCard>
  );
}
