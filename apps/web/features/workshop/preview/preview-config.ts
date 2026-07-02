/** Configuration partagée de la preview 3D Atelier. */

export const PREVIEW_BACKGROUND = "#fafaf8";

export const PREVIEW_MODEL_URL = "/preview/mock-cutter.stl";

export const PREVIEW_CAMERA = {
  fov: 38,
  position: [0.12, 0.65, 1.55] as [number, number, number],
  target: [0, 0.08, 0] as [number, number, number],
};

export const PREVIEW_CONTROL_LIMITS = {
  minDistance: 0.75,
  maxDistance: 2.8,
  minPolarAngle: Math.PI / 6,
  maxPolarAngle: Math.PI / 2.05,
  minAzimuthAngle: -Math.PI / 2.5,
  maxAzimuthAngle: Math.PI / 2.5,
};

export const PREVIEW_ROTATE_STEP_DEG = 45;
export const PREVIEW_ZOOM_FACTOR = 0.88;

export const PREVIEW_MATERIAL = {
  color: "#ede6dc",
  roughness: 0.42,
  metalness: 0.04,
};
