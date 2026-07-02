import { PerspectiveCamera } from "@react-three/drei";
import { PREVIEW_CAMERA } from "@/features/workshop/preview/preview-config";

export function PreviewCamera() {
  return (
    <PerspectiveCamera
      makeDefault
      fov={PREVIEW_CAMERA.fov}
      near={0.05}
      far={200}
      position={[1.35, 0.95, 1.35]}
    />
  );
}
