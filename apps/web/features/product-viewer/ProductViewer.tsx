"use client";

import dynamic from "next/dynamic";
import { useCallback, useMemo, useState } from "react";
import { cn } from "@/lib/cn";
import { ViewerStoreProvider } from "@/features/product-viewer/state/viewer-store";
import { RenderPresetProvider } from "@/features/product-viewer/state/render-preset-context";
import { ProductViewerToolbar } from "@/features/product-viewer/toolbar/ProductViewerToolbar";
import { getRenderPreset, type RenderPresetId } from "@/features/product-viewer/config/render-presets";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";

const ProductViewerCanvas = dynamic(
  () =>
    import("@/features/product-viewer/ProductViewerCanvas").then(
      (mod) => mod.ProductViewerCanvas,
    ),
  {
    ssr: false,
    loading: () => (
      <div
        className="absolute inset-0 flex items-center justify-center"
        style={{ background: getRenderPreset("hero").surfaceGradient }}
      >
        <div
          className="h-8 w-8 animate-pulse rounded-full bg-accent-lime/20"
          aria-hidden
        />
      </div>
    ),
  },
);

export interface ProductViewerProps {
  /** URL directe du modele — fallback si preview absent. */
  modelUrl?: string;
  /** Manifest Preview Asset (GLB + cameraHints + metadonnees). */
  preview?: PreviewAssetView;
  /** Preset de mise en scène — hero par défaut. */
  renderPreset?: RenderPresetId;
  className?: string;
}

/**
 * Viewer produit Cutterlab — composant independant.
 * Accepte un Preview Asset complet ou une modelUrl seule (legacy).
 */
export function ProductViewer({
  modelUrl,
  preview,
  renderPreset = "hero",
  className,
}: ProductViewerProps) {
  const [isFramed, setIsFramed] = useState(false);
  const handleFramed = useCallback(() => setIsFramed(true), []);

  const resolvedModelUrl = preview?.modelUrl ?? modelUrl;
  const cameraHints = preview?.cameraHints;
  const preset = useMemo(() => getRenderPreset(renderPreset), [renderPreset]);

  const canvasKey = useMemo(
    () => preview?.fixtureId ?? resolvedModelUrl ?? "missing-model",
    [preview?.fixtureId, resolvedModelUrl],
  );

  if (!resolvedModelUrl) {
    return (
      <div className={cn("flex h-full min-h-0 items-center justify-center px-6 text-center", className)}>
        <p className="text-xs text-foreground/50">Aperçu 3D indisponible — URL de modèle manquante.</p>
      </div>
    );
  }

  return (
    <RenderPresetProvider presetId={renderPreset}>
      <ViewerStoreProvider>
        <div className={cn("flex h-full min-h-0 flex-col", className)}>
          <div
            className="relative min-h-0 flex-1"
            style={{ background: preset.surfaceGradient }}
          >
            <div
              className={cn(
                "absolute inset-0 transition-opacity duration-500 ease-out",
                isFramed ? "opacity-100" : "opacity-0",
              )}
              aria-hidden={!isFramed}
            >
              <ProductViewerCanvas
                key={canvasKey}
                modelUrl={resolvedModelUrl}
                cameraHints={cameraHints}
                onFramed={handleFramed}
              />
            </div>

            {!isFramed ? (
              <div
                className="pointer-events-none absolute inset-0 z-10 flex flex-col items-center justify-center gap-3"
                aria-live="polite"
              >
                <div
                  className="h-7 w-7 animate-pulse rounded-full bg-accent-lime/20"
                  aria-hidden
                />
                <p className="text-xs font-medium text-foreground/50">
                  Préparation de l&apos;aperçu…
                </p>
              </div>
            ) : null}
          </div>

          <div className="shrink-0 border-t border-border/30 px-3 py-2.5">
            <ProductViewerToolbar />
          </div>
        </div>
      </ViewerStoreProvider>
    </RenderPresetProvider>
  );
}
