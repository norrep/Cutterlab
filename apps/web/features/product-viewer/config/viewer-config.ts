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

/** Caméra — lecture « contour héros » : légèrement moins réaliste, dessin immédiat. */
export const VIEWER_CAMERA = {
  fov: 24,
  azimuthDeg: 36,
  elevationDeg: 38,
} as const;

/**
 * Cadrage produit — calculé une seule fois au chargement.
 * Le contour de coupe domine le cadre ; intérieur et renforts restent secondaires.
 */
export const VIEWER_COMPOSITION = {
  targetAnchor: "cutting_edge" as const,
  widthFill: 0.82,
  heightFill: 0.66,
  opticalCenterNdcY: 0.22,
  silhouetteRatio: 0.92,
  distanceMargin: 0.88,
  refinePasses: 10,
} as const;

export const VIEWER_ORBIT = {
  dampingFactor: 0.088,
  rotateSpeed: 0.9,
  zoomSpeed: 1.05,
  /** Empêche la vue plongeante dans le creux — le contour reste lisible. */
  minPolarAngle: 0.52,
  maxPolarAngle: 1.32,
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
  /** Épaisseur visible de la zone de coupe (mm source → normalisé via viewerUnitsPerMm). */
  cuttingZoneMm: 1,
} as const;

/** Vert Cutterlab — zone de coupe (`--cl-accent-lime`). */
export const VIEWER_CUTTING_ZONE_COLOR = "#c5ef00";
