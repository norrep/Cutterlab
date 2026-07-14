"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { cn } from "@/lib/cn";
import { ViewerStoreProvider } from "@/features/product-viewer/state/viewer-store";
import { RenderPresetProvider } from "@/features/product-viewer/state/render-preset-context";
import { MaterialProfileProvider } from "@/features/rendering/hero-renderer/materials/material-profile-context";
import type { MaterialProfileId } from "@/features/rendering/hero-renderer/materials/material-profiles";
import { ProductViewerToolbar } from "@/features/product-viewer/toolbar/ProductViewerToolbar";
import { getRenderPreset, type RenderPresetId } from "@/features/product-viewer/config/render-presets";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import type { DevRevealControl } from "@/features/workshop/hero-moment/preview-v2-reveal-dev-control";
import { HeroMomentProvider, useHeroMoment } from "@/features/workshop/hero-moment";
import { HERO_MOMENT_INTERACTION } from "@/features/workshop/hero-moment/hero-moment-config";
import {
  PreviewAssetProvider,
  isProductionMeshStaticPipeline,
  isSingleProductShaderPipeline,
} from "@/features/product-viewer/state/preview-asset-context";
import { isWorkshopUpdateVisualActivity, usePreviewActivity } from "@/features/workshop/preview-activity";
import type { WorkshopViewerOrientation } from "@/features/workshop/workshop-viewer-orientation";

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
  /** Incrémenté à chaque regénération GLB — force le rechargement modèle. */
  modelRevision?: number;
  renderPreset?: RenderPresetId;
  materialProfile?: MaterialProfileId;
  variant?: ProductViewerVariant;
  /** Sprint 4C.1 — narration « La ligne se dresse » (atelier). */
  heroMoment?: boolean;
  /** Incrémenté à « Terminer les corrections » — rejoue Hero sans remount. */
  heroReplayKey?: number;
  /** Sprint 5.1 — points contour détecté (fallback : fixture étoile). */
  heroContourPoints?: string;
  /** Atelier — orientation par défaut (Y180, aligné contour 2D). */
  workshopOrientation?: WorkshopViewerOrientation;
  /** GLB affiché — fin de l'état previewStale. */
  onPreviewRefined?: (modelRevision: number) => void;
  /** Parenthèse correction — Hero en décor (~25 %). */
  correctionDecor?: boolean;
  onHeroMomentComplete?: () => void;
  /** Dev V2 — scrub / pause / replay reveal production statique. */
  devRevealControl?: DevRevealControl;
  className?: string;
}

export function ProductViewer(props: ProductViewerProps) {
  if (!props.heroMoment) {
    return <ProductViewerBody {...props} heroMoment={false} />;
  }

  return <ProductViewerHeroMoment {...props} heroMoment />;
}

function ProductViewerHeroMoment({
  heroContourPoints,
  preview,
  workshopOrientation,
  heroReplayKey = 0,
  devRevealControl,
  onHeroMomentComplete,
  ...props
}: ProductViewerProps) {
  const [cameraArmed, setCameraArmed] = useState(false);
  const detected = preview?.detectedContour;
  const animationMode = isProductionMeshStaticPipeline(preview)
    ? "production_static"
    : isSingleProductShaderPipeline(preview)
      ? "single_product"
      : "multi_region";

  return (
    <PreviewAssetProvider preview={preview}>
      <HeroMomentProvider
        enabled
        armed={cameraArmed}
        contourPoints={heroContourPoints}
        contourViewBoxWidth={detected?.viewBoxWidth ?? detected?.viewBoxSize ?? 200}
        contourViewBoxHeight={detected?.viewBoxHeight ?? detected?.viewBoxSize ?? 200}
        workshopModelRotateY180={workshopOrientation?.rotateY180 ?? false}
        animationMode={animationMode}
        devRevealControl={devRevealControl}
        onComplete={onHeroMomentComplete}
      >
        <HeroMomentReplayTrigger replayKey={heroReplayKey} />
        <ProductViewerBody
          {...props}
          preview={preview}
          workshopOrientation={workshopOrientation}
          heroMoment
          onCameraFramed={() => setCameraArmed(true)}
        />
      </HeroMomentProvider>
    </PreviewAssetProvider>
  );
}

/** Rejoue l'animation sans remount Canvas / modèle. */
function HeroMomentReplayTrigger({ replayKey }: { replayKey: number }) {
  const { reset } = useHeroMoment();
  const lastReplayKeyRef = useRef(0);

  useEffect(() => {
    if (replayKey <= 0 || replayKey === lastReplayKeyRef.current) return;
    lastReplayKeyRef.current = replayKey;
    reset();
  }, [replayKey, reset]);

  return null;
}

interface ProductViewerBodyProps extends ProductViewerProps {
  onCameraFramed?: () => void;
}

function ProductViewerBody({
  modelUrl,
  preview,
  modelRevision = 0,
  workshopOrientation,
  renderPreset = "hero",
  materialProfile,
  variant = "default",
  heroMoment = false,
  className,
  onCameraFramed,
  onPreviewRefined,
  correctionDecor = false,
  onHeroMomentComplete,
}: ProductViewerBodyProps) {
  const [isFramed, setIsFramed] = useState(false);
  const { state: momentState } = useHeroMoment();
  const previewActivity = usePreviewActivity();
  const workshopUpdateVisual = isWorkshopUpdateVisualActivity(previewActivity);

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
    !isStaticBoard &&
    !correctionDecor &&
    (!heroMoment || momentState.interactionEnabled);

  const [toolbarRevealed, setToolbarRevealed] = useState(!heroMoment);

  useEffect(() => {
    if (!heroMoment) {
      setToolbarRevealed(true);
      return;
    }
    if (!interactive) {
      setToolbarRevealed(false);
      return;
    }
    const timer = window.setTimeout(
      () => setToolbarRevealed(true),
      HERO_MOMENT_INTERACTION.toolbarRevealDelayMs,
    );
    return () => window.clearTimeout(timer);
  }, [heroMoment, interactive]);

  const showToolbar = !heroMoment ? interactive : toolbarRevealed;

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
        <PreviewAssetProvider preview={preview}>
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
                <div
                  className={cn(
                    "h-full w-full transition-opacity duration-300 ease-out",
                    isFramed && correctionDecor
                      ? "opacity-[0.25]"
                      : isFramed && workshopUpdateVisual
                        ? "opacity-[0.37]"
                        : "opacity-100",
                  )}
                >
                  <ProductViewerCanvas
                    key={canvasKey}
                    modelUrl={resolvedModelUrl}
                    modelRevision={modelRevision}
                    workshopOrientation={workshopOrientation}
                    preview={preview}
                    cameraHints={cameraHints}
                    interactive={interactive}
                    heroMoment={heroMoment}
                    onFramed={handleFramed}
                    onPreviewRefined={onPreviewRefined}
                  />
                </div>
              </div>

              {!isFramed ? (
                <div
                  className="pointer-events-none absolute inset-0 z-10 flex items-center justify-center"
                  aria-hidden
                >
                  <div className="h-7 w-7 animate-pulse rounded-full bg-accent-lime/20" />
                </div>
              ) : null}
            </div>

            {!isStaticBoard && !correctionDecor ? (
              <div
                className={cn(
                  "shrink-0 border-t border-border/30 px-3 py-2.5",
                  heroMoment &&
                    "transition-[opacity,transform] ease-out will-change-[opacity,transform]",
                  showToolbar
                    ? "pointer-events-auto opacity-100 translate-y-0"
                    : "pointer-events-none opacity-0 translate-y-1",
                )}
                style={
                  heroMoment
                    ? {
                        transitionDuration: `${HERO_MOMENT_INTERACTION.toolbarRevealDurationMs}ms`,
                      }
                    : undefined
                }
                aria-hidden={!showToolbar}
              >
                <ProductViewerToolbar />
              </div>
            ) : null}
            </div>
        </ViewerStoreProvider>
        </PreviewAssetProvider>
      </MaterialProfileProvider>
    </RenderPresetProvider>
  );
}
