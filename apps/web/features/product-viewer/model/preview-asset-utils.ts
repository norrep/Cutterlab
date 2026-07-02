import type { CameraHints } from "@/features/product-viewer/types/preview-asset";
import {
  VIEWER_CAMERA,
  VIEWER_COMPOSITION,
} from "@/features/product-viewer/config/viewer-config";

export interface ResolvedCameraHints {
  azimuthDeg: number;
  elevationDeg: number;
  opticalCenterNdcY: number;
  widthFill: number;
  heightFill: number;
  silhouetteRatio: number;
  distanceMargin: number;
}

export function resolveCameraHints(hints?: CameraHints): ResolvedCameraHints {
  return {
    azimuthDeg: hints?.azimuthDeg ?? VIEWER_CAMERA.azimuthDeg,
    elevationDeg: hints?.elevationDeg ?? VIEWER_CAMERA.elevationDeg,
    opticalCenterNdcY: hints?.opticalCenterNdcY ?? VIEWER_COMPOSITION.opticalCenterNdcY,
    widthFill: hints?.widthFill ?? VIEWER_COMPOSITION.widthFill,
    heightFill: hints?.heightFill ?? VIEWER_COMPOSITION.heightFill,
    silhouetteRatio: hints?.silhouetteRatio ?? VIEWER_COMPOSITION.silhouetteRatio,
    distanceMargin: hints?.distanceMargin ?? VIEWER_COMPOSITION.distanceMargin,
  };
}

export function isGlbUrl(url: string): boolean {
  const path = url.split("?")[0]?.toLowerCase() ?? "";
  return path.endsWith(".glb") || path.endsWith(".gltf");
}
