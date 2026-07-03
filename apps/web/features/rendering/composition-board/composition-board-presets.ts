import type { CameraHints } from "@/features/product-viewer/types/preview-asset";

/**
 * Intention photographique — pas un réglage caméra.
 * Chaque preset doit rester identifiable sans son titre.
 */
export interface CompositionBoardPreset {
  id: string;
  /** Titre visible en mode révélation (masqué en mode aveugle). */
  label: string;
  /** Une phrase : quelle vision artistique on choisit. */
  vision: string;
  hints: CameraHints;
}

/**
 * Planche A–J — 10 narrations franches, certaines presque « fausses ».
 * Ne pas merger en prod avant choix utilisateur.
 */
export const COMPOSITION_BOARD_PRESETS: CompositionBoardPreset[] = [
  {
    id: "A",
    label: "Vitrine musée",
    vision: "Objet de luxe — minuscule dans un océan de vide",
    hints: {
      fov: 30,
      azimuthDeg: 32,
      elevationDeg: 48,
      widthFill: 0.28,
      heightFill: 0.22,
      opticalCenterNdcX: 0,
      opticalCenterNdcY: -0.44,
      centerPullX: 0.06,
      centerPullY: 0.06,
      targetAnchor: "volume",
      distanceMargin: 1.08,
    },
  },
  {
    id: "B",
    label: "Dessin extrudé",
    vision: "Le contour est une ligne — pas un volume",
    hints: {
      fov: 16,
      azimuthDeg: 8,
      elevationDeg: 12,
      widthFill: 0.74,
      heightFill: 0.36,
      opticalCenterNdcX: 0,
      opticalCenterNdcY: 0.34,
      centerPullX: 0.1,
      centerPullY: 0.08,
      silhouetteRatio: 0.94,
      targetAnchor: "cutting_edge",
    },
  },
  {
    id: "C",
    label: "Plan technique",
    vision: "Prototype d'atelier — vue plongeante documentaire",
    hints: {
      fov: 28,
      azimuthDeg: 0,
      elevationDeg: 74,
      widthFill: 0.8,
      heightFill: 0.76,
      opticalCenterNdcX: 0,
      opticalCenterNdcY: -0.02,
      targetAnchor: "silhouette",
      distanceMargin: 0.92,
    },
  },
  {
    id: "D",
    label: "Fragment macro",
    vision: "On ne voit qu'un morceau — le reste est coupé",
    hints: {
      fov: 18,
      azimuthDeg: 68,
      elevationDeg: 54,
      widthFill: 0.92,
      heightFill: 0.42,
      opticalCenterNdcX: -0.46,
      opticalCenterNdcY: 0.4,
      centerPullX: 0,
      centerPullY: 0,
      allowClip: true,
      silhouetteRatio: 0.93,
      targetAnchor: "cutting_edge",
    },
  },
  {
    id: "E",
    label: "Contre-plongée rim",
    vision: "Le dessin devient volume — on regarde la lame depuis le sol",
    hints: {
      fov: 20,
      azimuthDeg: 36,
      elevationDeg: 10,
      widthFill: 0.7,
      heightFill: 0.54,
      opticalCenterNdcX: 0,
      opticalCenterNdcY: 0.5,
      centerPullX: 0.08,
      centerPullY: 0.05,
      silhouetteRatio: 0.94,
      targetAnchor: "cutting_edge",
    },
  },
  {
    id: "F",
    label: "Coin éditorial",
    vision: "Poster Nothing — objet relégué dans un coin, vide partout ailleurs",
    hints: {
      fov: 26,
      azimuthDeg: 42,
      elevationDeg: 32,
      widthFill: 0.38,
      heightFill: 0.3,
      opticalCenterNdcX: 0.62,
      opticalCenterNdcY: -0.54,
      centerPullX: 0,
      centerPullY: 0,
      allowClip: true,
      targetAnchor: "volume",
      distanceMargin: 1.02,
    },
  },
  {
    id: "G",
    label: "Pictogramme",
    vision: "Marque graphique — picto centré, respiration maximale",
    hints: {
      fov: 17,
      azimuthDeg: 14,
      elevationDeg: 18,
      widthFill: 0.22,
      heightFill: 0.18,
      opticalCenterNdcX: 0,
      opticalCenterNdcY: 0.04,
      centerPullX: 0.14,
      centerPullY: 0.14,
      silhouetteRatio: 0.94,
      targetAnchor: "cutting_edge",
      distanceMargin: 1.1,
    },
  },
  {
    id: "H",
    label: "Ombre graphique",
    vision: "L'ombre participe — objet en hauteur, trainée en bas",
    hints: {
      fov: 24,
      azimuthDeg: 54,
      elevationDeg: 20,
      widthFill: 0.56,
      heightFill: 0.46,
      opticalCenterNdcX: -0.14,
      opticalCenterNdcY: 0.38,
      centerPullX: 0.04,
      centerPullY: 0.04,
      targetAnchor: "base",
      distanceMargin: 0.96,
    },
  },
  {
    id: "I",
    label: "Silhouette profil",
    vision: "Découpe papier — quasi profil, presque 2D",
    hints: {
      fov: 14,
      azimuthDeg: 88,
      elevationDeg: 5,
      widthFill: 0.64,
      heightFill: 0.58,
      opticalCenterNdcX: 0,
      opticalCenterNdcY: 0.06,
      centerPullX: 0.12,
      centerPullY: 0.1,
      targetAnchor: "silhouette",
    },
  },
  {
    id: "J",
    label: "Catalogue générique",
    vision: "E-commerce banal — volontairement sans personnalité",
    hints: {
      fov: 34,
      azimuthDeg: 46,
      elevationDeg: 56,
      widthFill: 0.92,
      heightFill: 0.84,
      opticalCenterNdcX: 0,
      opticalCenterNdcY: -0.04,
      targetAnchor: "volume",
      distanceMargin: 0.88,
    },
  },
];

export function mergeCameraHints(
  base: CameraHints | undefined,
  override: CameraHints,
): CameraHints {
  return { ...base, ...override };
}
