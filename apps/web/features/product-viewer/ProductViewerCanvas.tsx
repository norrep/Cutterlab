"use client";

import { useCallback, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { PerspectiveCamera } from "@react-three/drei";
import * as THREE from "three";
import { BackgroundRig } from "@/features/product-viewer/rigs/BackgroundRig";
import { CameraRig } from "@/features/product-viewer/rigs/CameraRig";
import { LightingRig } from "@/features/product-viewer/rigs/LightingRig";
import { ModelRotation } from "@/features/product-viewer/rigs/ModelRotation";
import { OrbitController } from "@/features/product-viewer/rigs/OrbitController";
import { ShadowRig } from "@/features/product-viewer/rigs/ShadowRig";
import { ProductModel } from "@/features/product-viewer/model/ProductModel";
import {
  VIEWER_BACKGROUND,
  VIEWER_CAMERA,
  VIEWER_PRESENTATION,
} from "@/features/product-viewer/config/viewer-config";

interface ProductViewerCanvasProps {
  modelUrl: string;
  onFramed: () => void;
}

export function ProductViewerCanvas({ modelUrl, onFramed }: ProductViewerCanvasProps) {
  const [modelVersion, setModelVersion] = useState(0);

  const handleModelReady = useCallback(() => {
    setModelVersion((v) => v + 1);
  }, []);

  return (
    <Canvas
      dpr={[1, 1.75]}
      frameloop="always"
      gl={{
        antialias: true,
        alpha: false,
        powerPreference: "high-performance",
        toneMapping: THREE.ACESFilmicToneMapping,
        toneMappingExposure: VIEWER_PRESENTATION.toneMappingExposure,
      }}
      style={{
        width: "100%",
        height: "100%",
        display: "block",
        background: VIEWER_BACKGROUND,
      }}
    >
      <color attach="background" args={[VIEWER_BACKGROUND]} />
      <BackgroundRig />
      <PerspectiveCamera makeDefault fov={VIEWER_CAMERA.fov} near={0.05} far={200} />
      <LightingRig />
      <ShadowRig />
      <ProductModel modelUrl={modelUrl} onReady={handleModelReady} />
      <ModelRotation />
      <OrbitController />
      <CameraRig modelVersion={modelVersion} onFramed={onFramed} />
    </Canvas>
  );
}
