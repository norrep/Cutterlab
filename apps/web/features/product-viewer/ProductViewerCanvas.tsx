"use client";

import { useCallback, useMemo, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { PerspectiveCamera } from "@react-three/drei";
import * as THREE from "three";
import { HeroRenderer } from "@/features/rendering/hero-renderer";
import { CameraRig } from "@/features/product-viewer/rigs/CameraRig";
import { ModelRotation } from "@/features/product-viewer/rigs/ModelRotation";
import { OrbitController } from "@/features/product-viewer/rigs/OrbitController";
import { ProductModelSwap } from "@/features/product-viewer/model/ProductModelSwap";
import { resolveCameraHints } from "@/features/product-viewer/model/preview-asset-utils";
import { useRenderPreset } from "@/features/product-viewer/state/render-preset-context";
import { HERO_COMPOSER_CONFIG } from "@/features/rendering/hero-renderer/composer/composer-config";
import { initHeroRectAreaLightUniforms } from "@/features/rendering/hero-renderer/lighting/init-rect-area-light-uniforms";
import { getHeroViewportDpr } from "@/features/rendering/hero-renderer/quality/hero-viewport-dpr";
import { useHeroQualityTier } from "@/features/rendering/hero-renderer/quality/use-hero-quality-tier";

import type { CameraHints, PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import { AtelierRevealScene } from "@/features/workshop/atelier-reveal";
import { HeroMomentRig } from "@/features/workshop/hero-moment/HeroMomentRig";
import { HeroMomentContourLine } from "@/features/workshop/hero-moment/HeroMomentContourLine";
import { HeroInteractionHandoff } from "@/features/workshop/hero-moment/HeroInteractionHandoff";
import { useHeroMoment } from "@/features/workshop/hero-moment/HeroMomentContext";
import {
  isRefiningPreviewActivity,
  usePreviewActivity,
} from "@/features/workshop/preview-activity";

import {
  workshopOrientationEuler,
  type WorkshopViewerOrientation,
} from "@/features/workshop/workshop-viewer-orientation";
import {
  isProductionMeshStaticPipeline,
  usePreviewAsset,
} from "@/features/product-viewer/state/preview-asset-context";
import { PreviewPerformanceSampler } from "@/features/product-viewer/perf/PreviewPerformanceSampler";

interface ProductViewerCanvasProps {
  modelUrl: string;
  modelRevision?: number;
  workshopOrientation?: WorkshopViewerOrientation;
  preview?: PreviewAssetView;
  cameraHints?: CameraHints;
  interactive?: boolean;
  heroMoment?: boolean;
  onFramed: () => void;
  onPreviewRefined?: (modelRevision: number) => void;
}

export function ProductViewerCanvas({
  modelUrl,
  modelRevision = 0,
  workshopOrientation,
  preview,
  cameraHints,
  interactive = true,
  heroMoment = false,
  onFramed,
  onPreviewRefined,
}: ProductViewerCanvasProps) {
  const [modelReady, setModelReady] = useState(false);
  const [layoutGeneration, setLayoutGeneration] = useState(0);
  const { state: momentState } = useHeroMoment();
  const previewContext = usePreviewAsset();
  const productionMeshStatic = isProductionMeshStaticPipeline(
    preview ?? previewContext,
  );
  const previewActivity = usePreviewActivity();
  const refiningPreview = isRefiningPreviewActivity(previewActivity);
  const showHeroPresentation =
    heroMoment && !momentState.interactionEnabled && !productionMeshStatic;
  const showContourLine =
    !productionMeshStatic && (showHeroPresentation || refiningPreview);
  const detected = preview?.detectedContour;
  const preset = useRenderPreset();
  const tier = useHeroQualityTier();
  const viewportDpr = useMemo(() => getHeroViewportDpr(tier), [tier]);
  const resolvedHints = useMemo(() => resolveCameraHints(cameraHints), [cameraHints]);
  const modelVersion = modelReady ? 1 : 0;

  const handleModelReady = useCallback(() => {
    setModelReady(true);
  }, []);

  const handleModelSwap = useCallback(() => {
    setLayoutGeneration((generation) => generation + 1);
  }, []);

  const handlePreviewSettled = useCallback(
    (revision: number) => {
      onPreviewRefined?.(revision);
    },
    [onPreviewRefined],
  );

  const useAgxComposer = HERO_COMPOSER_CONFIG.enabled;

  const orientationEuler = useMemo(
    () =>
      workshopOrientation
        ? workshopOrientationEuler(workshopOrientation)
        : ([0, 0, 0] as [number, number, number]),
    [workshopOrientation],
  );
  const needsOrientationWrap = orientationEuler.some((angle) => angle !== 0);

  const modelTree = (
    <ProductModelSwap
      modelUrl={modelUrl}
      modelRevision={modelRevision}
      onReady={handleModelReady}
      onSwap={handleModelSwap}
      onSettled={handlePreviewSettled}
    />
  );

  return (
    <Canvas
      shadows
      dpr={viewportDpr}
      frameloop="always"
      gl={{
        antialias: true,
        alpha: true,
        powerPreference: "high-performance",
        toneMapping: useAgxComposer ? THREE.NoToneMapping : THREE.ACESFilmicToneMapping,
        toneMappingExposure: preset.toneMappingExposure,
      }}
      style={{
        width: "100%",
        height: "100%",
        display: "block",
        background: "transparent",
      }}
      onCreated={({ gl }) => {
        initHeroRectAreaLightUniforms();
        gl.shadowMap.enabled = true;
        gl.shadowMap.type = THREE.PCFSoftShadowMap;
        gl.setClearColor(preset.canvasClearColor, 0);
        if (useAgxComposer) {
          gl.toneMapping = THREE.AgXToneMapping;
          gl.toneMappingExposure = HERO_COMPOSER_CONFIG.exposure;
        }
      }}
    >
      <PerspectiveCamera makeDefault fov={resolvedHints.fov} near={0.05} far={200} />
      <HeroRenderer modelReady={modelReady}>
        {heroMoment ? (
          needsOrientationWrap ? (
            <group rotation={orientationEuler} name="WorkshopOrientationWrap">
              {modelTree}
            </group>
          ) : (
            modelTree
          )
        ) : needsOrientationWrap ? (
          <group rotation={orientationEuler}>{modelTree}</group>
        ) : (
          modelTree
        )}
        {heroMoment && !productionMeshStatic ? (
          <>
            <HeroInteractionHandoff />
            <HeroMomentRig />
            {showContourLine ? (
              <HeroMomentContourLine
                modelReady={modelReady}
                contourPoints={detected?.points}
                contourViewBoxWidth={detected?.viewBoxWidth ?? detected?.viewBoxSize ?? 200}
                contourViewBoxHeight={detected?.viewBoxHeight ?? detected?.viewBoxSize ?? 200}
              />
            ) : null}
          </>
        ) : refiningPreview && !productionMeshStatic ? (
          <HeroMomentContourLine
            modelReady={modelReady}
            contourPoints={detected?.points}
            contourViewBoxWidth={detected?.viewBoxWidth ?? detected?.viewBoxSize ?? 200}
            contourViewBoxHeight={detected?.viewBoxHeight ?? detected?.viewBoxSize ?? 200}
          />
        ) : null}
        {workshopOrientation != null ? (
          <AtelierRevealScene
            preview={preview}
            modelVersion={modelVersion}
            layoutGeneration={layoutGeneration}
            heroRevealEnabled={heroMoment && !productionMeshStatic}
          />
        ) : null}
        {interactive ? <ModelRotation /> : null}
        <PreviewPerformanceSampler
          modelUrl={modelUrl}
          enabled={process.env.NODE_ENV === "development"}
          modelReady={modelReady}
        />
        <OrbitController interactive={interactive} />
        <CameraRig modelVersion={modelVersion} cameraHints={cameraHints} onFramed={onFramed} />
      </HeroRenderer>
    </Canvas>
  );
}
