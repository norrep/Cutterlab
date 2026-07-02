import type { RefObject } from "react";
import { OrbitControls } from "@react-three/drei";
import { useThree } from "@react-three/fiber";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import { PREVIEW_CONTROL_LIMITS } from "@/features/workshop/preview/preview-config";
import { previewCameraDefaults } from "@/features/workshop/preview/preview-utils";

interface PreviewControlsProps {
  controlsRef: RefObject<OrbitControlsImpl | null>;
}

export function PreviewControls({ controlsRef }: PreviewControlsProps) {
  const invalidate = useThree((state) => state.invalidate);

  return (
    <OrbitControls
      ref={controlsRef}
      target={previewCameraDefaults.target}
      enablePan={false}
      enableDamping
      dampingFactor={0.09}
      rotateSpeed={0.55}
      zoomSpeed={0.75}
      minDistance={previewCameraDefaults.minDistance}
      maxDistance={previewCameraDefaults.maxDistance}
      minPolarAngle={PREVIEW_CONTROL_LIMITS.minPolarAngle}
      maxPolarAngle={PREVIEW_CONTROL_LIMITS.maxPolarAngle}
      minAzimuthAngle={PREVIEW_CONTROL_LIMITS.minAzimuthAngle}
      maxAzimuthAngle={PREVIEW_CONTROL_LIMITS.maxAzimuthAngle}
      onChange={() => invalidate()}
    />
  );
}
