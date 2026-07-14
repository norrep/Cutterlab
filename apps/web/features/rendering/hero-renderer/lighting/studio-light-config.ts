/**
 * Rig studio Hero — hiérarchie DA « le dessin est le héros ».
 * docs/rendering/DA_PHOTO_TARGET.md
 *
 * Matériau PLA FIGÉ — seules les softboxes / directionnels bougent ici.
 *
 * Sprint DA — modelé parois verticales :
 * - Grande softbox latérale (wallSoftbox) → dégradé diffus sur les faces de lame
 * - Fill caméra atténué → moins d'éclairage uniforme frontale
 * - Pas de rim visible
 *
 * Niveau 1 : cuttingEdge + keyDirection → contour de coupe (dessin)
 * Niveau 2  : wallSoftbox → épaisseur / relief des parois (gradient, pas reflet)
 * Niveau 3  : fill minimal → volume général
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

const KEY_DISTANCE = 8.4;
const EDGE_DISTANCE = 5.8;
const WALL_DISTANCE = 7.6;
const FILL_DISTANCE = 7.1;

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

/** N1 — Key arrière-droite : silhouette, pas de lumière frontale. */
const KEY_AZIMUTH_DEG = 154;
const KEY_ELEVATION_DEG = 52;
const KEY_POSITION = heroSphericalLightPosition(KEY_AZIMUTH_DEG, KEY_ELEVATION_DEG, KEY_DISTANCE);

/** N1 — Dessus lame : ligne de coupe lisible (directionnel, pas specular). */
const EDGE_AZIMUTH_DEG = 146;
const EDGE_ELEVATION_DEG = 68;
const EDGE_POSITION = heroSphericalLightPosition(EDGE_AZIMUTH_DEG, EDGE_ELEVATION_DEG, EDGE_DISTANCE);

/**
 * N2 — Grande softbox latérale : modelé diffus des parois verticales.
 * Azimut ~perpendiculaire à la caméra Hero — glisse sur les faces, pas de rim.
 */
const WALL_AZIMUTH_DEG = 104;
const WALL_ELEVATION_DEG = 34;
const WALL_POSITION = heroSphericalLightPosition(WALL_AZIMUTH_DEG, WALL_ELEVATION_DEG, WALL_DISTANCE);

/** N3 — Fill bas décalé : relève le volume sans aplatir les parois frontales. */
const FILL_AZIMUTH_DEG = VIEWER_CAMERA.azimuthDeg + 14;
const FILL_ELEVATION_DEG = 24;
const FILL_POSITION = heroSphericalLightPosition(FILL_AZIMUTH_DEG, FILL_ELEVATION_DEG, FILL_DISTANCE);

export const HERO_STUDIO_LIGHTING = {
  ambient: { intensity: 0.04, color: STUDIO_NEUTRAL },
  hemisphere: { sky: STUDIO_NEUTRAL, ground: "#eceae6", intensity: 0.088 },
  keyDirection: {
    position: KEY_POSITION,
    intensity: 0.44,
    color: "#ffffff",
  },
  cuttingEdge: {
    position: EDGE_POSITION,
    intensity: 1.06,
    color: "#ffffff",
  },
  fillDirectional: {
    position: FILL_POSITION,
    intensity: 0.065,
    color: STUDIO_WHITE,
  },
  /** Softbox principale — profondeur arrière, source large et douce. */
  keySoftbox: {
    position: KEY_POSITION,
    rotation: lookAtOriginRotation(KEY_POSITION),
    width: 18,
    height: 13,
    intensity: 2.65,
    color: STUDIO_NEUTRAL,
  },
  /** Sprint DA — modelé parois verticales (photographie produit). */
  wallSoftbox: {
    position: WALL_POSITION,
    rotation: lookAtOriginRotation(WALL_POSITION),
    width: 24,
    height: 15,
    intensity: 2.95,
    color: STUDIO_NEUTRAL,
  },
  /** Fill panel réduit — évite l'éclairage uniforme des faces verticales. */
  fillPanel: {
    position: FILL_POSITION,
    rotation: lookAtOriginRotation(FILL_POSITION),
    width: 8.5,
    height: 6,
    intensity: 0.95,
    color: STUDIO_WHITE,
  },
} as const satisfies {
  ambient: { intensity: number; color: string };
  hemisphere: { sky: string; ground: string; intensity: number };
  keyDirection: HeroStudioLightConfig;
  cuttingEdge: HeroStudioLightConfig;
  fillDirectional: HeroStudioLightConfig;
  keySoftbox: HeroStudioAreaLightConfig;
  wallSoftbox: HeroStudioAreaLightConfig;
  fillPanel: HeroStudioAreaLightConfig;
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
