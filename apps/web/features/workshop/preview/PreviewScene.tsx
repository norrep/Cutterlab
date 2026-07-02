"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import { Canvas } from "@react-three/fiber";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import { PreviewCamera } from "@/features/workshop/preview/PreviewCamera";
import { PreviewCameraRig } from "@/features/workshop/preview/PreviewCameraRig";
import { PreviewControls } from "@/features/workshop/preview/PreviewControls";
import { PreviewLights } from "@/features/workshop/preview/PreviewLights";
import { PreviewModelLayer } from "@/features/workshop/preview/PreviewModelLayer";
import { PreviewAmbientShadow } from "@/features/workshop/preview/PreviewAmbientShadow";
import {
  PREVIEW_BACKGROUND,
  PREVIEW_MODEL_URL,
  type PreviewLoadStatus,
} from "@/features/workshop/preview/preview-config";
import { previewDebugLog } from "@/features/workshop/preview/preview-utils";

interface PreviewSceneProps {
  controlsRef: RefObject<OrbitControlsImpl | null>;
  modelUrl?: string;
  modelRotationY?: number;
  onStatusChange?: (status: PreviewLoadStatus, detail?: string) => void;
}

function PreviewModelGroup({
  contentRef,
  modelRotationY = 0,
  modelUrl,
  onStatusChange,
  onModelReady,
}: {
  contentRef: RefObject<THREE.Group | null>;
  modelRotationY: number;
  modelUrl: string;
  onStatusChange?: PreviewSceneProps["onStatusChange"];
  onModelReady: () => void;
}) {
  useEffect(() => {
    if (contentRef.current) {
      contentRef.current.rotation.y = THREE.MathUtils.degToRad(modelRotationY);
    }
  }, [contentRef, modelRotationY]);

  return (
    <group ref={contentRef}>
      <PreviewModelLayer
        url={modelUrl}
        onStatusChange={onStatusChange}
        onModelReady={onModelReady}
      />
    </group>
  );
}

export function PreviewScene({
  controlsRef,
  modelUrl = PREVIEW_MODEL_URL,
  modelRotationY = 0,
  onStatusChange,
}: PreviewSceneProps) {
  const contentRef = useRef<THREE.Group>(null);
  const [fitVersion, setFitVersion] = useState(0);

  useEffect(() => {
    previewDebugLog("scene mount", { modelUrl, shadow: "ambient-radial" });
  }, [modelUrl]);

  const handleModelReady = () => {
    requestAnimationFrame(() => setFitVersion((value) => value + 1));
  };

  return (
    <Canvas
      dpr={[1, 1.75]}
      gl={{ antialias: true, alpha: false, powerPreference: "high-performance" }}
      style={{ width: "100%", height: "100%", display: "block", background: PREVIEW_BACKGROUND }}
      className="touch-none"
    >
      <color attach="background" args={[PREVIEW_BACKGROUND]} />
      <PreviewCamera />
      <PreviewLights />
      <PreviewModelGroup
        contentRef={contentRef}
        modelRotationY={modelRotationY}
        modelUrl={modelUrl}
        onStatusChange={onStatusChange}
        onModelReady={handleModelReady}
      />
      <PreviewAmbientShadow />
      <PreviewCameraRig
        controlsRef={controlsRef}
        contentRef={contentRef}
        fitVersion={fitVersion}
      />
      <PreviewControls controlsRef={controlsRef} />
    </Canvas>
  );
}
