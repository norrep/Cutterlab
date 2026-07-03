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
  /** Focale verticale (deg) — override par profil Directeur Artistique. */
  fov?: number;
  azimuthDeg?: number;
  elevationDeg?: number;
  /** Point optique cible en NDC (-1…1). Compose le cadre, ne vise pas seulement la lame. */
  opticalCenterNdcX?: number;
  opticalCenterNdcY?: number;
  widthFill?: number;
  heightFill?: number;
  silhouetteRatio?: number;
  distanceMargin?: number;
  /** base | volume | silhouette | cutting_edge | imprint_face */
  targetAnchor?: string;
  /** 0 = laisser l'objet hors-centre (poster, macro). */
  centerPullX?: number;
  centerPullY?: number;
  /** Autorise le débordement — recadrage graphique intentionnel. */
  allowClip?: boolean;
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
