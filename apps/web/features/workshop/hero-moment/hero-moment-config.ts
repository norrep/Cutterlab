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
  drop: 3050,
  /** Jump cut → languette */
  contact: 3180,
  /** Fin — orbit autorisée */
  endPause: 3200,
} as const;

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
export const HERO_MOMENT_LIFT_Y = 0.082;

/**
 * L'envol vertical démarre après le début de l'extrusion (fraction de la montée).
 * La lame pousse d'abord, puis le cutter s'arrache du sol.
 */
export const HERO_MOMENT_LIFT_ASCENT_START = 0.18;

/** Inclinaisons à l'apex — effet décollage / chute (degrés). */
export const HERO_MOMENT_FLIGHT_ROTATION = {
  pitchPeakDeg: -14,
  yawPeakDeg: 9,
  rollPeakDeg: 5,
  /** Oscillation légère en suspension (degrés). */
  suspendWobbleDeg: 1.8,
  /** Piqué bref en chute (degrés). */
  dropNoseDownDeg: 6,
} as const;

/**
 * Poignée — début dans la montée unifiée (fraction après pause).
 */
export const HERO_MOMENT_HANDLE_ASCENT_START = 0.22;

/**
 * Renforts — plus tard, quand la lame est déjà visible (fraction après pause).
 */
export const HERO_MOMENT_RIB_ASCENT_START = 0.52;

/** @deprecated Préférer HERO_MOMENT_HANDLE_ASCENT_START / HERO_MOMENT_RIB_ASCENT_START. */
export const HERO_MOMENT_ACCESSORY_ASCENT_START = HERO_MOMENT_HANDLE_ASCENT_START;

/** Décalage entre renforts (fraction du ease global). */
export const HERO_MOMENT_RIB_STAGGER = 0.22;

/** Vert Cutterlab — alias viewer (`--cl-accent-lime`). */
export const HERO_MOMENT_CUTTERLAB_LIME = VIEWER_CUTTING_ZONE_COLOR;

/** Rayon du tube mesh qui matérialise l'arête (espace modèle normalisé). */
export const HERO_MOMENT_EDGE_TUBE_RADIUS = 0.0024;

/** @deprecated Line2 — préférer HERO_MOMENT_EDGE_TUBE_RADIUS. */
export const HERO_MOMENT_CONTOUR_LINE_WIDTH = 3.6;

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

/** @deprecated Préférer easeOutQuint. */
export function easeOutQuart(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return 1 - (1 - c) ** 4;
}

/** @deprecated Préférer easeInQuint. */
export function easeInQuart(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return c ** 4;
}
