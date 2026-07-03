"use client";

import { OrbitControls } from "@react-three/drei";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
import { VIEWER_ORBIT } from "@/features/product-viewer/config/viewer-config";

/** Orbit type Sketchfab — rotation libre, zoom molette, pas de pan. */
export function OrbitController({ interactive = true }: { interactive?: boolean }) {
  const { controlsRef } = useViewerStore();

  return (
    <OrbitControls
      ref={controlsRef}
      makeDefault
      enableRotate={interactive}
      enableZoom={interactive}
      enablePan={false}
      enableDamping
      dampingFactor={VIEWER_ORBIT.dampingFactor}
      rotateSpeed={VIEWER_ORBIT.rotateSpeed}
      zoomSpeed={VIEWER_ORBIT.zoomSpeed}
      minPolarAngle={VIEWER_ORBIT.minPolarAngle}
      maxPolarAngle={VIEWER_ORBIT.maxPolarAngle}
    />
  );
}
