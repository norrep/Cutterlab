/** Configuration partagée de la preview 3D Atelier. */

export const PREVIEW_BACKGROUND = "#f7f3ec";

/** Taille max du modèle après normalisation (unités Three.js). */
export const PREVIEW_MODEL_TARGET_SIZE = 1.05;

/** Part de la preview occupée par l'objet (0–1). */
export const PREVIEW_FILL_RATIO = 0.64;

/** STL généré par scripts/generate_preview_sample.py (moteur Python). */
export const PREVIEW_MODEL_URL = "/preview/sample-cutter.stl";

export const PREVIEW_CAMERA = {
  fov: 32,
};

export const PREVIEW_CONTROL_LIMITS = {
  minPolarAngle: Math.PI / 6,
  maxPolarAngle: Math.PI / 2.15,
  minAzimuthAngle: -Math.PI / 1.6,
  maxAzimuthAngle: Math.PI / 1.6,
};

export const PREVIEW_ROTATE_STEP_DEG = 45;
export const PREVIEW_ZOOM_FACTOR = 0.84;

export const PREVIEW_MATERIAL = {
  color: "#e8dcc8",
  roughness: 0.82,
  metalness: 0,
};

export type PreviewLoadStatus = "loading" | "loaded-stl" | "loaded-fallback" | "error";
