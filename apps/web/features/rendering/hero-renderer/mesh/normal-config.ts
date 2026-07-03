/**
 * Normales / crease angle — Hero Product Renderer étape 3.
 * Côté rendu uniquement (pas de modification Preview Asset / GLB export).
 */

export interface HeroNormalConfig {
  enabled: boolean;
  /** Angle max (degrés) entre faces pour lisser une arête — au-delà, arête dure. */
  creaseAngleDeg: number;
  /** Précision soudure position (géométrie normalisée ~1.1 unités). */
  weldPrecision: number;
}

/** N1 — Arêtes contour nettes (90° lame), parois intérieures lissées. */
export const HERO_NORMAL_CONFIG: HeroNormalConfig = {
  enabled: true,
  creaseAngleDeg: 48,
  weldPrecision: 1e-5,
};
