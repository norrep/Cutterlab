/** Configuration globale du ProductViewer — caméra, orbit, composition. */

export const VIEWER_BACKGROUND = "#faf8f4";

/** Fond studio — radial gradient très subtil (presque invisible). */
export const VIEWER_BACKDROP = {
  center: "#fefcf9",
  mid: "#faf8f4",
  edge: "#f2ebe3",
  stops: [0, 0.55, 1] as const,
} as const;

/** Rendu présentation — indépendant du cadrage caméra. */
export const VIEWER_PRESENTATION = {
  toneMappingExposure: 1.07,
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

export const VIEWER_LIGHTING = {
  ambient: { intensity: 0.14, color: "#fff9f4" },
  key: { position: [3.4, 5.2, 2.6] as const, intensity: 1.02, color: "#fff0dc" },
  fill: { position: [-2.6, 2.8, 3.2] as const, intensity: 0.11, color: "#fffaf6" },
  rim: { position: [-0.8, 4.2, -4.8] as const, intensity: 0.16, color: "#fff5eb" },
  hemisphere: { sky: "#fffdf9", ground: "#e9e0d6", intensity: 0.13 },
} as const;

export const VIEWER_SHADOW = {
  radius: 0.52,
  opacity: 0.92,
  centerAlpha: 0.048,
  midAlpha: 0.014,
  color: { r: 52, g: 44, b: 36 },
} as const;
