import type { CameraHints } from "@/features/product-viewer/types/preview-asset";
import {
  VIEWER_CAMERA,
  VIEWER_COMPOSITION,
} from "@/features/product-viewer/config/viewer-config";

export interface ResolvedCameraHints {
  fov: number;
  azimuthDeg: number;
  elevationDeg: number;
  opticalCenterNdcX: number;
  opticalCenterNdcY: number;
  widthFill: number;
  heightFill: number;
  silhouetteRatio: number;
  distanceMargin: number;
  targetAnchor: string;
  centerPullX: number;
  centerPullY: number;
  allowClip: boolean;
}

export function resolveCameraHints(hints?: CameraHints): ResolvedCameraHints {
  return {
    fov: hints?.fov ?? VIEWER_CAMERA.fov,
    azimuthDeg: hints?.azimuthDeg ?? VIEWER_CAMERA.azimuthDeg,
    elevationDeg: hints?.elevationDeg ?? VIEWER_CAMERA.elevationDeg,
    opticalCenterNdcX: hints?.opticalCenterNdcX ?? 0,
    opticalCenterNdcY: hints?.opticalCenterNdcY ?? VIEWER_COMPOSITION.opticalCenterNdcY,
    widthFill: hints?.widthFill ?? VIEWER_COMPOSITION.widthFill,
    heightFill: hints?.heightFill ?? VIEWER_COMPOSITION.heightFill,
    silhouetteRatio: hints?.silhouetteRatio ?? VIEWER_COMPOSITION.silhouetteRatio,
    distanceMargin: hints?.distanceMargin ?? VIEWER_COMPOSITION.distanceMargin,
    targetAnchor: hints?.targetAnchor ?? VIEWER_COMPOSITION.targetAnchor,
    centerPullX: hints?.centerPullX ?? 0.18,
    centerPullY: hints?.centerPullY ?? 0.14,
    allowClip: hints?.allowClip ?? false,
  };
}

export function isGlbUrl(url: string): boolean {
  const path = url.split("?")[0]?.toLowerCase() ?? "";
  return path.endsWith(".glb") || path.endsWith(".gltf");
}
