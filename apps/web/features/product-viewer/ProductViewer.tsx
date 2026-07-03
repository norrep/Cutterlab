"use client";

import dynamic from "next/dynamic";
import { useCallback, useMemo, useState } from "react";
import { cn } from "@/lib/cn";
import { ViewerStoreProvider } from "@/features/product-viewer/state/viewer-store";
import { RenderPresetProvider } from "@/features/product-viewer/state/render-preset-context";
import { MaterialProfileProvider } from "@/features/rendering/hero-renderer/materials/material-profile-context";
import type { MaterialProfileId } from "@/features/rendering/hero-renderer/materials/material-profiles";
import { ProductViewerToolbar } from "@/features/product-viewer/toolbar/ProductViewerToolbar";
import { getRenderPreset, type RenderPresetId } from "@/features/product-viewer/config/render-presets";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import { HeroMomentProvider, useHeroMoment } from "@/features/workshop/hero-moment";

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

export type ProductViewerVariant = "default" | "static-board";

export interface ProductViewerProps {
  modelUrl?: string;
  preview?: PreviewAssetView;
  renderPreset?: RenderPresetId;
  materialProfile?: MaterialProfileId;
  variant?: ProductViewerVariant;
  /** Sprint 4C.1 — narration « La ligne se dresse » (atelier). */
  heroMoment?: boolean;
  className?: string;
}

export function ProductViewer(props: ProductViewerProps) {
  if (!props.heroMoment) {
    return <ProductViewerBody {...props} heroMoment={false} />;
  }

  return <ProductViewerHeroMoment {...props} heroMoment />;
}

function ProductViewerHeroMoment(props: ProductViewerProps) {
  const [cameraArmed, setCameraArmed] = useState(false);

  return (
    <HeroMomentProvider enabled armed={cameraArmed}>
      <ProductViewerBody
        {...props}
        heroMoment
        onCameraFramed={() => setCameraArmed(true)}
      />
    </HeroMomentProvider>
  );
}

interface ProductViewerBodyProps extends ProductViewerProps {
  onCameraFramed?: () => void;
}

function ProductViewerBody({
  modelUrl,
  preview,
  renderPreset = "hero",
  materialProfile,
  variant = "default",
  heroMoment = false,
  className,
  onCameraFramed,
}: ProductViewerBodyProps) {
  const [isFramed, setIsFramed] = useState(false);
  const { state: momentState } = useHeroMoment();

  const handleFramed = useCallback(() => {
    setIsFramed(true);
    onCameraFramed?.();
  }, [onCameraFramed]);

  const isStaticBoard = variant === "static-board";
  const resolvedModelUrl = preview?.modelUrl ?? modelUrl;
  const cameraHints = preview?.cameraHints;
  const preset = useMemo(() => getRenderPreset(renderPreset), [renderPreset]);

  const canvasKey = useMemo(
    () => preview?.fixtureId ?? resolvedModelUrl ?? "missing-model",
    [preview?.fixtureId, resolvedModelUrl],
  );

  const interactive =
    !isStaticBoard && (!heroMoment || momentState.interactionEnabled);

  if (!resolvedModelUrl) {
    return (
      <div className={cn("flex h-full min-h-0 items-center justify-center px-6 text-center", className)}>
        <p className="text-xs text-foreground/50">Aperçu 3D indisponible — URL de modèle manquante.</p>
      </div>
    );
  }

  return (
    <RenderPresetProvider presetId={renderPreset}>
      <MaterialProfileProvider profileId={materialProfile ?? preset.materialProfileId}>
        <ViewerStoreProvider>
          <div className={cn("flex h-full min-h-0 flex-col", className)}>
            <div
              className="relative min-h-0 flex-1"
              style={{ background: preset.surfaceGradient }}
            >
              <div
                className={cn(
                  "absolute inset-0 transition-opacity duration-300 ease-out",
                  isFramed ? "opacity-100" : "opacity-0",
                )}
                aria-hidden={!isFramed}
              >
                <ProductViewerCanvas
                  key={canvasKey}
                  modelUrl={resolvedModelUrl}
                  cameraHints={cameraHints}
                  interactive={interactive}
                  heroMoment={heroMoment}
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

            {!isStaticBoard ? (
              <div
                className={cn(
                  "shrink-0 border-t border-border/30 px-3 py-2.5",
                  !interactive && heroMoment && "invisible pointer-events-none",
                )}
                aria-hidden={!interactive}
              >
                <ProductViewerToolbar />
              </div>
            ) : null}
          </div>
        </ViewerStoreProvider>
      </MaterialProfileProvider>
    </RenderPresetProvider>
  );
}
