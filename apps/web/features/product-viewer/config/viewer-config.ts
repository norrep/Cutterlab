/** Configuration globale du ProductViewer — caméra, orbit, composition (hors rendu visuel). */

import { HERO_RENDER_PRESET } from "@/features/product-viewer/config/render-presets";

/** @deprecated Préférer getRenderPreset("hero").surfaceGradient */
export const VIEWER_SURFACE_GRADIENT = HERO_RENDER_PRESET.surfaceGradient;

/** @deprecated Préférer getRenderPreset("hero").canvasClearColor */
export const VIEWER_BACKGROUND = HERO_RENDER_PRESET.canvasClearColor;

/** @deprecated Préférer getRenderPreset("hero").toneMappingExposure */
export const VIEWER_PRESENTATION = {
  toneMappingExposure: HERO_RENDER_PRESET.toneMappingExposure,
} as const;

export const VIEWER_CAMERA = {
  fov: 26,
  azimuthDeg: 40,
  elevationDeg: 50,
} as const;

/** Cadrage produit — calculé une seule fois au chargement. */
export const VIEWER_COMPOSITION = {
  widthFill: 0.75,
  heightFill: 0.72,
  opticalCenterNdcY: 0.12,
  silhouetteRatio: 0.88,
  distanceMargin: 0.85,
  refinePasses: 10,
} as const;

export const VIEWER_ORBIT = {
  dampingFactor: 0.088,
  rotateSpeed: 0.9,
  zoomSpeed: 1.05,
} as const;

export const VIEWER_INTERACTION = {
  rotateStepDeg: 45,
  rotateLerpSpeed: 7,
  zoomFactor: 0.72,
  zoomDurationMs: 520,
  resetDurationMs: 720,
} as const;

export const VIEWER_MODEL = {
  targetMaxSize: 1.1,
  groundOffset: 0.003,
} as const;
