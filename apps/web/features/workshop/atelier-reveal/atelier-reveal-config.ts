/** Atelier reveal — grille métrique et mesure contextuelle. */

import { HERO_MOMENT_TIMING } from "@/features/workshop/hero-moment/hero-moment-config";

export const ATELIER_REVEAL_CONFIG = {
  /** Grille visible dès la montée — plateau déjà là. */
  gridPresenceMs: HERO_MOMENT_TIMING.pause,
  /** Légère montée en contraste au contact. */
  gridBoostStartMs: HERO_MOMENT_TIMING.contact,
  gridBoostMs: 1400,
  tableY: 0.00055,
  /** Grille métrique — 1 carreau = 10 × 10 mm. */
  gridMinorMm: 10,
  gridMajorMm: 50,
  gridSuperMm: 100,
  /** Marge autour de l'empreinte (mm). */
  gridPaddingMm: 30,
  /** Niveau grille avant boost (fraction du max). */
  gridBaselineLevel: 0.52,
  /** Opacité lignes 10 mm — fond discret. */
  gridMinorOpacity: 0.1,
  /** Opacité lignes 50 mm — repère intermédiaire. */
  gridMajorOpacity: 0.19,
  /** Opacité lignes 100 mm — grand repère. */
  gridSuperOpacity: 0.27,
  /** Épaisseur écran (px) — hiérarchie 10 / 50 / 100 mm. */
  gridMinorLineWidth: 1,
  gridMajorLineWidth: 2,
  gridSuperLineWidth: 2.85,
  /** Repères distance sur le tapis — tous les 50 mm. */
  gridLabelIntervalMm: 50,
  gridLabelMaxMm: 250,
  /** Taille typo (mm réels sur le plateau). */
  gridLabelSizeMm: 4.5,
  /** Bande de marge depuis le bord du plateau (mm). */
  gridLabelBandMm: 11,
  /** Marge anti-chevauchement avec l'objet (mm). */
  gridLabelObjectMarginMm: 6,
  /** Opacité repères — imprimés sur le tapis. */
  gridLabelOpacity: 0.38,
  /** Fondu radial — désactivé pour évaluer la hiérarchie. */
  gridFadeEnabled: false,
  /** Zone centrale pleine opacité (fraction du demi-plateau). */
  gridFadeInnerRatio: 0.58,
  /** Opacité minimale aux bords (fraction de l'opacité de base). */
  gridFadeEdgeFactor: 0.3,
  /** Atténuation plateau pendant regen. */
  plateauStaleMultiplier: 0.65,
  /** Mesure max — épaisseur écran constante (px). */
  maxDimensionCoteLineWidthPx: 2.5,
  maxDimensionCoteLineOpacity: 1,
  maxDimensionCoteLabelOpacity: 1,
  /** Label — typo écran constante (px). */
  maxDimensionCoteLabelFontPx: 14,
  maxDimensionCoteLabelPaddingPx: 6,
  /** Espace écran entre la ligne et le label (px). */
  maxDimensionCoteLabelGapPx: 5,
  /** Points d'extrémité — diamètre écran constant (px). */
  attachedMeasurePointSizePx: 6,
  attachedMeasurePointOpacity: 1,
  /** Flottement au-dessus de la lame (mm). */
  attachedMeasureFloatAboveMm: 5,
  /** Lerp géométrie cote au changement de taille. */
  maxDimensionCoteLerpSpeed: 7.5,
} as const;
