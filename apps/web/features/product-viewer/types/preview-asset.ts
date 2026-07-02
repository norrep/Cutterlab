/** Contrat Preview Asset — aligne manifest Python et API future. */

export interface PreviewAssetBounds {
  min: [number, number, number];
  max: [number, number, number];
  center: [number, number, number];
  size: [number, number, number];
  volume: number;
}

export interface PreviewAssetOrientation {
  upAxis: string;
  groundPlane: string;
  frameOrigin: [number, number, number];
}

export interface PreviewAssetMetrics {
  faceCount: number;
  fileSizeBytes: number;
  engineVersion?: string;
}

/** Intention de presentation — output moteur, input optionnel viewer. */
export interface CameraHints {
  azimuthDeg?: number;
  elevationDeg?: number;
  opticalCenterNdcY?: number;
  widthFill?: number;
  heightFill?: number;
  silhouetteRatio?: number;
  distanceMargin?: number;
  targetAnchor?: string;
  priority?: "width" | "height" | "balanced" | string;
}

export interface PreviewAssetView {
  fixtureId?: string;
  schemaVersion: number;
  toolType: string;
  modelUrl: string;
  bounds: PreviewAssetBounds;
  orientation: PreviewAssetOrientation;
  metrics: PreviewAssetMetrics;
  cameraHints?: CameraHints;
}
