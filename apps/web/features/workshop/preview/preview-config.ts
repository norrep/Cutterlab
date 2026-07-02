/** Configuration partagée de la preview 3D Atelier. */

/** Fond blanc cassé — contraste doux avec l'objet ivoire. */
export const PREVIEW_BACKGROUND = "#f9f7f2";

/** Taille max du modèle après normalisation (unités Three.js). */
export const PREVIEW_MODEL_TARGET_SIZE = 1.1;

/** Part de la preview occupée par l'objet (0–1). Cible ~75–80 %. */
export const PREVIEW_FILL_RATIO = 0.77;

/** Marge anti-clipping après auto-fit (≥ 1). */
export const PREVIEW_CAMERA_FIT_MARGIN = 1.02;

/** STL généré par scripts/generate_preview_sample.py (moteur Python). */
export const PREVIEW_MODEL_URL = "/preview/sample-cutter.stl";

export const PREVIEW_CAMERA = {
  fov: 30,
};

export const PREVIEW_CONTROL_LIMITS = {
  minPolarAngle: Math.PI / 6,
  maxPolarAngle: Math.PI / 2.15,
  minAzimuthAngle: -Math.PI / 1.6,
  maxAzimuthAngle: Math.PI / 1.6,
};

export const PREVIEW_ROTATE_STEP_DEG = 45;
export const PREVIEW_ZOOM_FACTOR = 0.84;

/** PLA premium — crème / ivoire, mat propre. */
export const PREVIEW_MATERIAL = {
  color: "#faf6ee",
  roughness: 0.7,
  metalness: 0,
  emissive: "#fffdf9",
  emissiveIntensity: 0.038,
};

/** Ombre radiale discrète — pas de plateau ni sol visible. */
export const PREVIEW_SHADOW = {
  radius: 0.48,
  opacity: 1,
};

export type PreviewLoadStatus = "loading" | "loaded-stl" | "loaded-fallback" | "error";
