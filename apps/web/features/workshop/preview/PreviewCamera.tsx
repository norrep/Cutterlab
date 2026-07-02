import { PerspectiveCamera } from "@react-three/drei";
import { PREVIEW_CAMERA } from "@/features/workshop/preview/preview-config";

export function PreviewCamera() {
  return (
    <PerspectiveCamera
      makeDefault
      fov={PREVIEW_CAMERA.fov}
      position={PREVIEW_CAMERA.position}
      near={0.1}
      far={100}
    />
  );
}
