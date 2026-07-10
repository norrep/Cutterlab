/** Feedback dimension v2 — mode mesure temporaire (slider uniquement). */

export const CONTEXTUAL_MEASURE_CONFIG = {
  fadeInMs: 180,
  holdAfterChangeMs: 800,
  fadeOutMs: 320,
  /** Cutter +8 % de luminosité pendant le mode mesure. */
  cutterBrightnessBoost: 0.08,
  /** Grille −20 % d'opacité pendant le mode mesure. */
  gridOpacityFactor: 0.8,
  /** Animation entrée — ligne depuis le centre (ms). */
  revealDrawMs: 180,
  /** Points visibles avant la ligne (fraction du reveal). */
  revealPointsLead: 0.22,
} as const;
