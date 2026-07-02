"use client";

import { Suspense, type RefObject } from "react";
import { Canvas } from "@react-three/fiber";
import { ContactShadows } from "@react-three/drei";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import { PreviewCamera } from "@/features/workshop/preview/PreviewCamera";
import { PreviewControls } from "@/features/workshop/preview/PreviewControls";
import { PreviewEnvironment } from "@/features/workshop/preview/PreviewEnvironment";
import { PreviewLights } from "@/features/workshop/preview/PreviewLights";
import { PreviewModel } from "@/features/workshop/preview/PreviewModel";
import {
  PREVIEW_BACKGROUND,
  PREVIEW_MODEL_URL,
} from "@/features/workshop/preview/preview-config";

interface PreviewSceneProps {
  controlsRef: RefObject<OrbitControlsImpl | null>;
  modelUrl?: string;
}

export function PreviewScene({
  controlsRef,
  modelUrl = PREVIEW_MODEL_URL,
}: PreviewSceneProps) {
  return (
    <Canvas
      shadows
      dpr={[1, 2]}
      gl={{ antialias: true, alpha: false }}
      className="h-full w-full touch-none"
    >
      <color attach="background" args={[PREVIEW_BACKGROUND]} />
      <PreviewCamera />
      <PreviewLights />
      <PreviewEnvironment />
      <Suspense fallback={null}>
        <PreviewModel url={modelUrl} />
      </Suspense>
      <ContactShadows
        position={[0, -0.02, 0]}
        opacity={0.28}
        scale={3}
        blur={2.4}
        far={1.2}
        color="#1a1a1a"
      />
      <PreviewControls controlsRef={controlsRef} />
    </Canvas>
  );
}
