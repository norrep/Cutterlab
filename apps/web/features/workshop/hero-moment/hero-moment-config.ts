/** Sprint 4C.1 — Hero Moment · timings (ms). Durée totale ~3,2 s. */

import { VIEWER_CUTTING_ZONE_COLOR } from "@/features/product-viewer/config/viewer-config";

export const HERO_MOMENT_TIMING = {
  /** Contour détecté Cutterlab — trait seul, avant toute extrusion */
  detectedContour: 550,
  /** Respiration sur le contour */
  pause: 780,
  /** Fin montée unifiée — extrusion + envol + accessoires */
  extrude: 2200,
  /** Pause au sommet */
  suspend: 2520,
  /** Contact au sol */
  drop: 3120,
  /** Jump cut → languette */
  contact: 3240,
  /** Fin — orbit autorisée */
  endPause: 3260,
} as const;

/** Révélation monobloc — voir production-static-levitation-config.ts (V2.1). */
export {
  PRODUCTION_STATIC_LEVITATION,
  PRODUCTION_STATIC_REVEAL,
} from "@/features/workshop/hero-moment/production-static-levitation-config";

/**
 * Contour détecté et simplifié par Cutterlab — seule source 2D du Hero Moment.
 * (Fixtures atelier : test-star.svg)
 */
export const HERO_MOMENT_DETECTED_CONTOUR_URL = "/fixtures/test-star.svg";

/** @deprecated Alias — même asset que le contour détecté. */
export const HERO_MOMENT_CONTOUR_URL = HERO_MOMENT_DETECTED_CONTOUR_URL;

/** Points du contour détecté (viewBox 0 0 200 200). */
export const HERO_MOMENT_CONTOUR_POINTS =
  "100,18 119,74 178,74 130,112 148,174 100,136 52,174 70,112 22,74 81,74";

/** Hauteur max de l'envol (unités viewer normalisées). */
export const HERO_MOMENT_LIFT_Y = 0.16;

/**
 * L'envol vertical démarre après le début de l'extrusion (fraction de la montée).
 * La lame pousse d'abord, puis le cutter s'arrache du sol.
 */
export const HERO_MOMENT_LIFT_ASCENT_START = 0.18;

/**
 * Rotation — début du geste (fraction linéaire après pause).
 * Arc sinusoïdal unique (pitch + yaw couplés).
 */
export const HERO_MOMENT_ROTATION_GESTURE_START = 0.32;

/** Rotation envol — arc unique vers la caméra (degrés). */
export const HERO_MOMENT_FLIGHT_ROTATION = {
  pitchPeakDeg: 11,
  yawPeakDeg: 13,
} as const;

/**
 * Fraction initiale de la chute sans mouvement — le cutter « accroche » au sommet
 * avant de lâcher pris.
 */
export const HERO_MOMENT_DROP_HANG_FRACTION = 0.14;

/**
 * Poignée — début dans la montée unifiée (fraction après pause).
 */
export const HERO_MOMENT_HANDLE_ASCENT_START = 0.22;

/**
 * Renforts — plus tard, quand la lame est déjà visible (fraction après pause).
 */
export const HERO_MOMENT_RIB_ASCENT_START = 0.52;

/** Décalage entre renforts (fraction du ease global). */
export const HERO_MOMENT_RIB_STAGGER = 0.22;

/** Sprint 4C.3 — révélation toolbar post-animation. */
export const HERO_MOMENT_INTERACTION = {
  toolbarRevealDelayMs: 160,
  toolbarRevealDurationMs: 420,
} as const;

/** Vert Cutterlab — alias viewer (`--cl-accent-lime`). */
export const HERO_MOMENT_CUTTERLAB_LIME = VIEWER_CUTTING_ZONE_COLOR;

/** Rayon du tube mesh qui matérialise l'arête (espace modèle normalisé). */
export const HERO_MOMENT_EDGE_TUBE_RADIUS = 0.0024;

export function easeOutCubic(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return 1 - (1 - c) ** 3;
}

export function easeInCubic(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return c * c * c;
}

/** Montée — décélère en douceur (extrusion, envol, accessoires). */
export function easeOutQuint(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return 1 - (1 - c) ** 5;
}

/** Chute lourde — accélère vers le sol. */
export function easeInQuint(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return c ** 5;
}

/** Sinusoïdal — arc rotation (dérivée nulle aux extrémités). */
export function easeInOutSine(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return -(Math.cos(Math.PI * c) - 1) / 2;
}
