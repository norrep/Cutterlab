/** Contrat Preview Asset — aligne manifest Python et API future. */

import type {
  TopologyDecision,
  UserTopologyChoices,
} from "@/features/import/topology-decision";

export interface ManualVisualValidation {
  status: "pending" | "approved" | "rejected";
  validatedBy: string | null;
  validatedAt: string | null;
  notes: string[];
}

export interface FunctionalBandDescriptor {
  enabled: boolean;
  heightMm?: number;
  color?: string;
  bandTopPreviewZ?: number;
  bandBottomPreviewZ?: number;
}

export interface PreviewGeometryDescriptor {
  source: string;
  pipelineVersion: string;
  regionStrategy?: "multi_region" | "shader" | "none";
  optimized?: boolean;
  faceCount?: number;
  reconstructed?: boolean;
  decimated?: boolean;
}

export interface PreviewAssetBounds {
  min: [number, number, number];
  max: [number, number, number];
  center: [number, number, number];
  size: [number, number, number];
  volume: number;
}

export interface PreviewAssetOrientation {
  upAxis: string;
  groundPlane: string;
  frameOrigin: [number, number, number];
}

export interface PreviewAssetMetrics {
  faceCount: number;
  fileSizeBytes: number;
  engineVersion?: string;
}

/** Sprint 6.5.2 — taille max & dimensions calculées (manifest Atelier). */
export interface WorkshopSizeInfo {
  maxDimensionMm: number;
  computedWidthMm: number;
  computedHeightMm: number;
  aspectRatio: number;
  sizeClass: string;
}

/** Intention de presentation — output moteur, input optionnel viewer. */
export interface CameraHints {
  /** Focale verticale (deg) — override par profil Directeur Artistique. */
  fov?: number;
  azimuthDeg?: number;
  elevationDeg?: number;
  /** Point optique cible en NDC (-1…1). Compose le cadre, ne vise pas seulement la lame. */
  opticalCenterNdcX?: number;
  opticalCenterNdcY?: number;
  widthFill?: number;
  heightFill?: number;
  silhouetteRatio?: number;
  distanceMargin?: number;
  /** base | volume | silhouette | cutting_edge | imprint_face */
  targetAnchor?: string;
  /** 0 = laisser l'objet hors-centre (poster, macro). */
  centerPullX?: number;
  centerPullY?: number;
  /** Autorise le débordement — recadrage graphique intentionnel. */
  allowClip?: boolean;
  priority?: "width" | "height" | "balanced" | string;
}

export interface PreviewAssetView {
  fixtureId?: string;
  schemaVersion: number;
  toolType: string;
  modelUrl: string;
  bounds: PreviewAssetBounds;
  orientation: PreviewAssetOrientation;
  metrics: PreviewAssetMetrics;
  cameraHints?: CameraHints;
  /** Sprint 5.1 — contour détecté Cutterlab (pas le fichier importé brut). */
  detectedContour?: {
    svgUrl?: string;
    points?: string;
    viewBoxSize?: number;
    viewBoxWidth?: number;
    viewBoxHeight?: number;
  };
  /** Sprint 6.5.1 ter — bénéfices Companion (pas de technique). */
  companionIntro?: string;
  companionMessages?: string[];
  lowConfidenceNote?: string;
  /** Atelier — rotations viewer (Y = tourner face caméra). */
  workshopPreview?: {
    rotateY180?: boolean;
    rotateZ180?: boolean;
    /** @deprecated Ignoré — préférer rotateZ180 explicite */
    flipModelY?: boolean;
    /** Workshop production_mesh_static — viewer statique, pas de Hero. */
    productionMeshStatic?: boolean;
    /** Dev-only — modes de rendu single_product sur /workshop/dev-preview-compare */
    devSingleProductRenderMode?:
      | "standard_material"
      | "hero_static"
      | "hero_no_discard"
      | "hero_current";
    /** Dev-only — parité matériau production_mesh_static dans /workshop */
    devProductionMaterialMode?: "atelier_static" | "standard_raw";
    /** Dev-only — gate validation V2 (référence / bande / reveal). */
    devProductionStaticValidationMode?:
      | "production_static_reference"
      | "functional_band_only"
      | "functional_band_and_reveal";
    /** Dev-only — masque diagnostic lame / poignée / nervures. */
    devFunctionalBandDiagnostic?: boolean;
  };
  /** Sprint 6.5.2 — taille max & dimensions calculées. */
  workshopSize?: WorkshopSizeInfo;
  /** Phase 2 — bande fonctionnelle shader (pas de nœud cutting_zone). */
  functionalBand?: FunctionalBandDescriptor;
  /** Validation visuelle Atelier — statut pending tant qu'aucun humain n'approuve. */
  manualVisualValidation?: ManualVisualValidation;
  /** Traçabilité pipeline preview. */
  previewGeometry?: PreviewGeometryDescriptor;
  /** Décision topologique — confirmation composants / intérieurs. */
  topologyDecision?: TopologyDecision;
  /** Choix utilisateur appliqués après confirmation. */
  userDecisions?: UserTopologyChoices;
}
