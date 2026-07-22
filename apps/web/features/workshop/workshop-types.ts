import type { ToolChoiceId } from "@/features/home/mock-data";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import type { ImportDetectionSnapshot, ImportUxStep } from "@/features/import/import-step-types";
import type { RasterCropState } from "@/features/workshop/raster-crop-state";
import type {
  TopologyDecision,
  UserTopologyChoices,
} from "@/features/import/topology-decision";
import type {
  WorkshopCleaningSettings,
  WorkshopImportStatus,
  WorkshopPreviewPipelineStatus,
} from "@/features/workshop/import-workshop-drawing";
import { DEFAULT_WORKSHOP_CLEANING } from "@/features/workshop/import-workshop-drawing";

export type { WorkshopImportStatus, WorkshopPreviewPipelineStatus };
export type { TopologyDecision, UserTopologyChoices } from "@/features/import/topology-decision";

/** Material Intelligence — intent utilisateur Atelier. */
export type MaterialIntentId = "clay" | "food_dough" | "creative_dough" | "polymer_clay";

/** @deprecated Migration localStorage uniquement. */
export type LegacyUseCaseId = "ceramic" | "pastry" | "polymer" | "other";

export interface WorkshopDraft {
  projectName: string;
  hasDrawing: boolean;
  drawingLabel: string;
  toolType: ToolChoiceId;
  sizeCm: number;
  /** Ratio largeur/hauteur du motif — hydraté depuis le manifest preview. */
  aspectRatio: number;
  materialIntent: MaterialIntentId;
  analysisReady: boolean;
  importStatus: WorkshopImportStatus;
  importError: string | null;
  importSessionId: string | null;
  preview: PreviewAssetView | null;
  /** Dernière preview validée — affichée pendant regénération. */
  lastValidPreview: PreviewAssetView | null;
  detectedContourUrl: string | null;
  sourceType: "svg" | "image" | null;
  sourcePreviewUrl: string | null;
  cleaning: WorkshopCleaningSettings;
  correctionOpen: boolean;
  /** @deprecated Remplacé par importStep === "crop". */
  manualCropOpen: boolean;
  /** Parcours UX Import — crop, vérification topologique, ou atelier. */
  importStep: ImportUxStep;
  /** Décision topologique renvoyée par le backend (si ambiguïté). */
  topologyDecision: TopologyDecision | null;
  /** Choix utilisateur confirmés pour reprocess. */
  userTopologyChoices: UserTopologyChoices | null;
  /** Détection auto Smart Import (raster uniquement). */
  importDetection: ImportDetectionSnapshot | null;
  /** Recadrage raster — repère image source (pas le viewport). */
  rasterCrop: RasterCropState | null;
  /** Recadrage rouvert depuis « Ajuster le dessin ». */
  cropAdjustOpen: boolean;
  previewRevision: number;
  /** Cache-bust contour SVG sans recharger le GLB. */
  contourRevision: number;
  pipelineStatus: WorkshopPreviewPipelineStatus;
  pipelineError: string | null;
  /** Affinage en cours — du slider validé jusqu'au GLB affiché. */
  previewStale: boolean;
  /** Réglages en vigueur pour lastValidPreview (rollback). */
  lastAppliedCleaning: WorkshopCleaningSettings | null;
}

export const CUTTER_SIZE_BOUNDS = {
  minMaxDimensionMm: 10,
  maxMaxDimensionMm: 250,
  minCm: 1,
  maxCm: 25,
  defaultCm: 8,
} as const;

/** Tampon — limites actuelles jusqu'à spécification dédiée. */
export const STAMP_SIZE_BOUNDS = {
  minMaxDimensionMm: 60,
  maxMaxDimensionMm: 150,
  minCm: 6,
  maxCm: 15,
  defaultCm: 8,
} as const;

/** @deprecated Préférer workshopSizeBoundsForTool("cutter") */
export const WORKSHOP_SIZE = CUTTER_SIZE_BOUNDS;

export const WORKSHOP_STORAGE_KEY = "cutterlab-workshop-draft";

export const MATERIAL_INTENT_OPTIONS: {
  id: MaterialIntentId;
  emoji: string;
  label: string;
  subtitle: string;
}[] = [
  { id: "clay", emoji: "🏺", label: "Argile", subtitle: "Terre, grès, porcelaine…" },
  { id: "food_dough", emoji: "🍪", label: "Pâte alimentaire", subtitle: "Biscuits, pâte à sucre…" },
  { id: "creative_dough", emoji: "🎨", label: "Pâte créative", subtitle: "Pâte à modeler, pâte à sel…" },
  { id: "polymer_clay", emoji: "🧩", label: "Argile polymère", subtitle: "Fimo, Cernit, Sculpey…" },
];

/**
 * @future Material Tasks — sous-intentions par famille (ex. biscuits, génoise, pâte à sucre)
 * sans créer de nouveaux MaterialIntent. Voir FUTURE_IDEAS.md.
 */
export const MATERIAL_TASKS_FUTURE_ENABLED = true as const;

const LEGACY_USE_CASE_TO_MATERIAL_INTENT: Record<LegacyUseCaseId, MaterialIntentId> = {
  ceramic: "clay",
  pastry: "food_dough",
  polymer: "polymer_clay",
  other: "creative_dough",
};

export function legacyUseCaseToMaterialIntent(useCase: string): MaterialIntentId | null {
  if (useCase in LEGACY_USE_CASE_TO_MATERIAL_INTENT) {
    return LEGACY_USE_CASE_TO_MATERIAL_INTENT[useCase as LegacyUseCaseId];
  }
  const known = MATERIAL_INTENT_OPTIONS.find((option) => option.id === useCase);
  return known ? known.id : null;
}

export function hydrateMaterialIntent(raw: {
  materialIntent?: MaterialIntentId | null;
  useCase?: LegacyUseCaseId | string | null;
}): MaterialIntentId {
  if (raw.materialIntent) return raw.materialIntent;
  if (raw.useCase) {
    return legacyUseCaseToMaterialIntent(raw.useCase) ?? "clay";
  }
  return "clay";
}

export function labelForMaterialIntent(materialIntent: MaterialIntentId): string {
  return (
    MATERIAL_INTENT_OPTIONS.find((option) => option.id === materialIntent)?.label ??
    materialIntent
  );
}

export function createDefaultWorkshopDraft(): WorkshopDraft {
  return {
    projectName: "",
    hasDrawing: false,
    drawingLabel: "",
    toolType: "cutter",
    sizeCm: CUTTER_SIZE_BOUNDS.defaultCm,
    aspectRatio: 1,
    materialIntent: "clay",
    analysisReady: false,
    importStatus: "idle",
    importError: null,
    importSessionId: null,
    preview: null,
    lastValidPreview: null,
    detectedContourUrl: null,
    sourceType: null,
    sourcePreviewUrl: null,
    cleaning: { ...DEFAULT_WORKSHOP_CLEANING },
    correctionOpen: false,
    manualCropOpen: false,
    importStep: "atelier",
    topologyDecision: null,
    userTopologyChoices: null,
    importDetection: null,
    rasterCrop: null,
    cropAdjustOpen: false,
    previewRevision: 0,
    contourRevision: 0,
    pipelineStatus: "idle",
    pipelineError: null,
    previewStale: false,
    lastAppliedCleaning: null,
  };
}

export function estimateMockPriceEur(): number {
  return 24.9;
}

export type WorkshopSizeClass = "SMALL" | "MEDIUM" | "LARGE" | "XL";

export interface WorkshopSizeInfo {
  maxDimensionMm: number;
  computedWidthMm: number;
  computedHeightMm: number;
  aspectRatio: number;
  sizeClass: WorkshopSizeClass;
}

export function workshopSizeBoundsForTool(toolType: ToolChoiceId) {
  return toolType === "cutter" ? CUTTER_SIZE_BOUNDS : STAMP_SIZE_BOUNDS;
}

export function clampSizeCmForTool(sizeCm: number, toolType: ToolChoiceId): number {
  const { minCm, maxCm } = workshopSizeBoundsForTool(toolType);
  return Math.min(maxCm, Math.max(minCm, sizeCm));
}

export function clampMaxDimensionMmForTool(
  maxDimensionMm: number,
  toolType: ToolChoiceId,
): number {
  const { minMaxDimensionMm, maxMaxDimensionMm } = workshopSizeBoundsForTool(toolType);
  return Math.min(maxMaxDimensionMm, Math.max(minMaxDimensionMm, maxDimensionMm));
}

export function isMaxDimensionMmInBounds(
  maxDimensionMm: number,
  toolType: ToolChoiceId,
): boolean {
  const { minMaxDimensionMm, maxMaxDimensionMm } = workshopSizeBoundsForTool(toolType);
  return maxDimensionMm >= minMaxDimensionMm && maxDimensionMm <= maxMaxDimensionMm;
}

export function sizeBoundsHintForTool(toolType: ToolChoiceId): string | null {
  if (toolType === "cutter") {
    return "Les emporte-pièces peuvent mesurer entre 1 cm et 25 cm.";
  }
  return null;
}

export function maxDimensionMmFromSizeCm(sizeCm: number): number {
  return Math.round(sizeCm * 10);
}

export function computeDimensionsFromMaxAndAspect(
  maxDimensionMm: number,
  aspectRatio: number,
): { width: number; height: number } {
  const ratio = aspectRatio > 0 ? aspectRatio : 1;
  if (ratio >= 1) {
    return {
      width: Math.round(maxDimensionMm),
      height: Math.round(maxDimensionMm / ratio),
    };
  }
  return {
    width: Math.round(maxDimensionMm * ratio),
    height: Math.round(maxDimensionMm),
  };
}

export function formatWorkshopDimensionsLabel(options: {
  workshopSize?: WorkshopSizeInfo | null;
  maxDimensionMm?: number;
  aspectRatio?: number;
  /** Si true, ignore computedWidthMm du manifest (évite dérive liée au crop). */
  preferUserMaxDimension?: boolean;
}): string {
  const userMax = options.maxDimensionMm;
  const ratio =
    options.aspectRatio ??
    (options.workshopSize?.aspectRatio && options.workshopSize.aspectRatio > 0
      ? options.workshopSize.aspectRatio
      : 1);

  if (options.preferUserMaxDimension && userMax != null && userMax > 0) {
    return formatEstimatedDimensions(userMax, ratio);
  }

  const ws = options.workshopSize;
  if (ws?.computedWidthMm != null && ws?.computedHeightMm != null) {
    return `${Math.round(ws.computedWidthMm)} × ${Math.round(ws.computedHeightMm)} mm environ`;
  }
  return formatEstimatedDimensions(options.maxDimensionMm ?? 80, ratio);
}

export function formatEstimatedDimensions(
  maxDimensionMm: number,
  aspectRatio: number = 1,
): string {
  const { width, height } = computeDimensionsFromMaxAndAspect(maxDimensionMm, aspectRatio);
  return `${width} × ${height} mm environ`;
}

/** Affichage utilisateur — ex. `10,5 cm`. */
export function formatSizeCmDisplay(sizeCm: number): string {
  const rounded = Math.round(sizeCm * 10) / 10;
  const text = Number.isInteger(rounded)
    ? String(rounded)
    : rounded.toFixed(1).replace(".", ",");
  return `${text} cm`;
}

export function formatMeasureLabelMm(maxDimensionMm: number): string {
  return `${Math.round(maxDimensionMm)} mm`;
}

export function formatMeasureLabelCm(maxDimensionMm: number): string {
  return formatSizeCmDisplay(maxDimensionMm / 10);
}

export function formatMaxSizeLabel(sizeCm: number): string {
  const max = maxDimensionMmFromSizeCm(sizeCm);
  return formatMaxSizeLabelFromMm(max);
}

export function formatMaxSizeLabelFromMm(maxDimensionMm: number): string {
  return `≈ ${Math.round(maxDimensionMm)} mm max`;
}

/** @deprecated Utiliser formatMaxSizeLabel + formatEstimatedDimensions */
export function approximateDimensionsMm(sizeCm: number): { width: number; height: number } {
  const max = maxDimensionMmFromSizeCm(sizeCm);
  return computeDimensionsFromMaxAndAspect(max, 1);
}

/** @deprecated Utiliser formatMaxSizeLabel */
export function approximateSizeLabelMm(sizeCm: number): string {
  return formatMaxSizeLabel(sizeCm);
}

export function labelForToolType(toolType: ToolChoiceId): string {
  return toolType === "cutter" ? "Emporte-pièce" : "Tampon";
}

/** Textes legacy interdits en UI — utilisé par les tests. */
export const LEGACY_WORKSHOP_VOCABULARY = [
  "À quoi servira votre outil ?",
  "paramètres techniques selon votre usage",
  "Céramique",
  "Pâtisserie",
  "Pâte polymère",
  "Autre usage",
] as const;
