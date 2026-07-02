import { OrbitControls } from "@react-three/drei";
import { useThree } from "@react-three/fiber";
import type { RefObject } from "react";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import {
  PREVIEW_CAMERA,
  PREVIEW_CONTROL_LIMITS,
} from "@/features/workshop/preview/preview-config";

interface PreviewControlsProps {
  controlsRef: RefObject<OrbitControlsImpl | null>;
}

export function PreviewControls({ controlsRef }: PreviewControlsProps) {
  const invalidate = useThree((state) => state.invalidate);

  return (
    <OrbitControls
      ref={controlsRef}
      target={PREVIEW_CAMERA.target}
      enablePan={false}
      enableDamping
      dampingFactor={0.08}
      rotateSpeed={0.65}
      zoomSpeed={0.85}
      minDistance={PREVIEW_CONTROL_LIMITS.minDistance}
      maxDistance={PREVIEW_CONTROL_LIMITS.maxDistance}
      minPolarAngle={PREVIEW_CONTROL_LIMITS.minPolarAngle}
      maxPolarAngle={PREVIEW_CONTROL_LIMITS.maxPolarAngle}
      minAzimuthAngle={PREVIEW_CONTROL_LIMITS.minAzimuthAngle}
      maxAzimuthAngle={PREVIEW_CONTROL_LIMITS.maxAzimuthAngle}
      onChange={() => invalidate()}
    />
  );
}
