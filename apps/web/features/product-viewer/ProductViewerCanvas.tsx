"use client";

import { useCallback, useMemo, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { PerspectiveCamera } from "@react-three/drei";
import * as THREE from "three";
import { HeroRenderer } from "@/features/rendering/hero-renderer";
import { CameraRig } from "@/features/product-viewer/rigs/CameraRig";
import { ModelRotation } from "@/features/product-viewer/rigs/ModelRotation";
import { OrbitController } from "@/features/product-viewer/rigs/OrbitController";
import { ProductModel } from "@/features/product-viewer/model/ProductModel";
import { useRenderPreset } from "@/features/product-viewer/state/render-preset-context";
import { HERO_COMPOSER_CONFIG } from "@/features/rendering/hero-renderer/composer/composer-config";
import { initHeroRectAreaLightUniforms } from "@/features/rendering/hero-renderer/lighting/init-rect-area-light-uniforms";
import { getHeroViewportDpr } from "@/features/rendering/hero-renderer/quality/hero-viewport-dpr";
import { useHeroQualityTier } from "@/features/rendering/hero-renderer/quality/use-hero-quality-tier";

import type { CameraHints } from "@/features/product-viewer/types/preview-asset";
import { HeroMomentRig } from "@/features/workshop/hero-moment/HeroMomentRig";
import { HeroMomentContourLine } from "@/features/workshop/hero-moment/HeroMomentContourLine";
import { useHeroMoment } from "@/features/workshop/hero-moment/HeroMomentContext";

import {
  resolveCameraHints,
} from "@/features/product-viewer/model/preview-asset-utils";

interface ProductViewerCanvasProps {
  modelUrl: string;
  cameraHints?: CameraHints;
  interactive?: boolean;
  heroMoment?: boolean;
  onFramed: () => void;
}

export function ProductViewerCanvas({
  modelUrl,
  cameraHints,
  interactive = true,
  heroMoment = false,
  onFramed,
}: ProductViewerCanvasProps) {
  const [modelVersion, setModelVersion] = useState(0);
  const { state: momentState } = useHeroMoment();
  const showHeroPresentation = heroMoment && !momentState.interactionEnabled;
  const preset = useRenderPreset();
  const tier = useHeroQualityTier();
  const viewportDpr = useMemo(() => getHeroViewportDpr(tier), [tier]);
  const resolvedHints = useMemo(() => resolveCameraHints(cameraHints), [cameraHints]);
  const modelReady = modelVersion > 0;
  const useAgxComposer = HERO_COMPOSER_CONFIG.enabled;

  const handleModelReady = useCallback(() => {
    setModelVersion((v) => v + 1);
  }, []);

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
        <ProductModel modelUrl={modelUrl} onReady={handleModelReady} />
        {heroMoment ? (
          <>
            <HeroMomentRig />
            {showHeroPresentation ? (
              <HeroMomentContourLine modelReady={modelReady} />
            ) : null}
          </>
        ) : null}
        {interactive ? <ModelRotation /> : null}
        <OrbitController interactive={interactive} />
        <CameraRig modelVersion={modelVersion} cameraHints={cameraHints} onFramed={onFramed} />
      </HeroRenderer>
    </Canvas>
  );
}
