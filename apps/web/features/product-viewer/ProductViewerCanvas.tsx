"use client";

import { useCallback, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { PerspectiveCamera } from "@react-three/drei";
import * as THREE from "three";
import { CameraRig } from "@/features/product-viewer/rigs/CameraRig";
import { LightingRig } from "@/features/product-viewer/rigs/LightingRig";
import { ModelRotation } from "@/features/product-viewer/rigs/ModelRotation";
import { OrbitController } from "@/features/product-viewer/rigs/OrbitController";
import { ShadowRig } from "@/features/product-viewer/rigs/ShadowRig";
import { ProductModel } from "@/features/product-viewer/model/ProductModel";
import { VIEWER_CAMERA } from "@/features/product-viewer/config/viewer-config";
import { useRenderPreset } from "@/features/product-viewer/state/render-preset-context";

import type { CameraHints } from "@/features/product-viewer/types/preview-asset";

interface ProductViewerCanvasProps {
  modelUrl: string;
  cameraHints?: CameraHints;
  onFramed: () => void;
}

export function ProductViewerCanvas({ modelUrl, cameraHints, onFramed }: ProductViewerCanvasProps) {
  const [modelVersion, setModelVersion] = useState(0);
  const preset = useRenderPreset();

  const handleModelReady = useCallback(() => {
    setModelVersion((v) => v + 1);
  }, []);

  return (
    <Canvas
      dpr={[1, 1.75]}
      frameloop="always"
      gl={{
        antialias: true,
        alpha: true,
        powerPreference: "high-performance",
        toneMapping: THREE.ACESFilmicToneMapping,
        toneMappingExposure: preset.toneMappingExposure,
      }}
      style={{
        width: "100%",
        height: "100%",
        display: "block",
        background: "transparent",
      }}
      onCreated={({ gl }) => {
        gl.setClearColor(preset.canvasClearColor, 0);
      }}
    >
      <PerspectiveCamera makeDefault fov={VIEWER_CAMERA.fov} near={0.05} far={200} />
      <LightingRig />
      <ShadowRig />
      <ProductModel modelUrl={modelUrl} onReady={handleModelReady} />
      <ModelRotation />
      <OrbitController />
      <CameraRig modelVersion={modelVersion} cameraHints={cameraHints} onFramed={onFramed} />
    </Canvas>
  );
}
