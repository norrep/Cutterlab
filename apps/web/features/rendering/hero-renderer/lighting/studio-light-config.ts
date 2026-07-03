/**
 * Rig studio Hero — hiérarchie DA « le dessin est le héros ».
 * docs/rendering/DA_PHOTO_TARGET.md
 *
 * Matériau PLA FIGÉ — lumière guide le regard, pas d'éclairage uniforme.
 *
 * Niveau 1 : cuttingEdge + keyDirection → contour de coupe (dessin)
 * Niveau 2–3 : fill minimal → volume / grandes surfaces secondaires
 * Niveau 4   : pas de lumière creux → renforts via N8AO seul
 */

import { VIEWER_CAMERA } from "@/features/product-viewer/config/viewer-config";
import { lookAtOriginRotation } from "@/features/rendering/hero-renderer/lighting/look-at-origin-rotation";

export interface HeroStudioLightConfig {
  position: readonly [number, number, number];
  intensity: number;
  color: string;
}

export interface HeroStudioAreaLightConfig {
  position: readonly [number, number, number];
  rotation: readonly [number, number, number];
  width: number;
  height: number;
  intensity: number;
  color: string;
}

export type HeroStudioKeyConfig = HeroStudioLightConfig;

const KEY_DISTANCE = 8.2;
const EDGE_DISTANCE = 5.8;
const FILL_DISTANCE = 6.6;
const RIM_DISTANCE = 9;

const STUDIO_WHITE = "#fdf8f2";
const STUDIO_NEUTRAL = "#fafaf8";

function degToRad(deg: number): number {
  return (deg * Math.PI) / 180;
}

export function heroSphericalLightPosition(
  azimuthDeg: number,
  elevationDeg: number,
  distance = KEY_DISTANCE,
): readonly [number, number, number] {
  const az = degToRad(azimuthDeg);
  const el = degToRad(elevationDeg);
  return [
    distance * Math.cos(el) * Math.sin(az),
    distance * Math.sin(el),
    distance * Math.cos(el) * Math.cos(az),
  ] as const;
}

/** N1 — Key arrière-droite : liseré silhouette + ombre portée. */
const KEY_AZIMUTH_DEG = 152;
const KEY_ELEVATION_DEG = 56;
const KEY_POSITION = heroSphericalLightPosition(KEY_AZIMUTH_DEG, KEY_ELEVATION_DEG, KEY_DISTANCE);

/** N1 — Contour de coupe : dessus lame, zone la plus lisible (pas plus blanc, mieux découpé). */
const EDGE_AZIMUTH_DEG = 148;
const EDGE_ELEVATION_DEG = 70;
const EDGE_POSITION = heroSphericalLightPosition(EDGE_AZIMUTH_DEG, EDGE_ELEVATION_DEG, EDGE_DISTANCE);

/** N2–3 — Fill caméra bas : extérieur lisible, intérieur ~12 % moins éclairé. */
const FILL_AZIMUTH_DEG = VIEWER_CAMERA.azimuthDeg;
const FILL_ELEVATION_DEG = 34;
const FILL_POSITION = heroSphericalLightPosition(FILL_AZIMUTH_DEG, FILL_ELEVATION_DEG, FILL_DISTANCE);

/** Silhouette — ne rivalise jamais avec le contour. */
const RIM_AZIMUTH_DEG = VIEWER_CAMERA.azimuthDeg + 198;
const RIM_ELEVATION_DEG = 16;
const RIM_POSITION = heroSphericalLightPosition(RIM_AZIMUTH_DEG, RIM_ELEVATION_DEG, RIM_DISTANCE);

export const HERO_STUDIO_LIGHTING = {
  ambient: { intensity: 0.046, color: STUDIO_NEUTRAL },
  hemisphere: { sky: STUDIO_NEUTRAL, ground: "#eceae6", intensity: 0.098 },
  keyDirection: {
    position: KEY_POSITION,
    intensity: 0.52,
    color: "#ffffff",
  },
  /** N1 — Héros : ligne de coupe = dessin utilisateur. */
  cuttingEdge: {
    position: EDGE_POSITION,
    intensity: 1.22,
    color: "#ffffff",
  },
  fillDirectional: {
    position: FILL_POSITION,
    intensity: 0.15,
    color: STUDIO_WHITE,
  },
  keySoftbox: {
    position: KEY_POSITION,
    rotation: lookAtOriginRotation(KEY_POSITION),
    width: 15,
    height: 11,
    intensity: 3.2,
    color: STUDIO_NEUTRAL,
  },
  fillPanel: {
    position: FILL_POSITION,
    rotation: lookAtOriginRotation(FILL_POSITION),
    width: 12,
    height: 8.5,
    intensity: 2.2,
    color: STUDIO_WHITE,
  },
  rim: {
    position: RIM_POSITION,
    intensity: 0.028,
    color: "#ffffff",
  },
} as const satisfies {
  ambient: { intensity: number; color: string };
  hemisphere: { sky: string; ground: string; intensity: number };
  keyDirection: HeroStudioLightConfig;
  cuttingEdge: HeroStudioLightConfig;
  fillDirectional: HeroStudioLightConfig;
  keySoftbox: HeroStudioAreaLightConfig;
  fillPanel: HeroStudioAreaLightConfig;
  rim: HeroStudioLightConfig;
};

export const HERO_STUDIO_KEY: HeroStudioKeyConfig = HERO_STUDIO_LIGHTING.keyDirection;

export function heroShadowCatcherOffset(
  keyPosition: readonly [number, number, number],
  distance: number,
): readonly [number, number, number] {
  const [x, , z] = keyPosition;
  const horizontal = Math.hypot(x, z);
  if (horizontal < 1e-6) return [0, 0, 0];
  return [(-x / horizontal) * distance, 0, (-z / horizontal) * distance] as const;
}

export function heroShadowLightPosition(
  keyPosition: readonly [number, number, number],
  scale = 1.85,
): readonly [number, number, number] {
  return [
    keyPosition[0] * scale,
    keyPosition[1] * scale,
    keyPosition[2] * scale,
  ] as const;
}
