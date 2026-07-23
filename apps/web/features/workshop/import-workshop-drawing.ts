import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import type {
  TopologyDecision,
  UserTopologyChoices,
} from "@/features/import/topology-decision";

export type WorkshopImportStatus =
  | "idle"
  | "uploading"
  | "analyzing"
  | "ready"
  | "error";

export type WorkshopPreviewPipelineStatus =
  | "idle"
  | "cleaning"
  | "waitingForPreview"
  | "generatingPreview"
  | "ready"
  | "error";

export interface WorkshopManualCropBox {
  /** Fraction 0–1 relative à l'image source (après resize moteur). */
  x: number;
  y: number;
  width: number;
  height: number;
}

export type WorkshopContourFidelity = "inside" | "center" | "outside";

export interface WorkshopCleaningSettings {
  denoise: number;
  smooth: number;
  invert: boolean;
  autoCrop: boolean;
  useManualCrop: boolean;
  manualCrop: WorkshopManualCropBox | null;
  contourFidelity: WorkshopContourFidelity;
}

export const DEFAULT_MANUAL_CROP: WorkshopManualCropBox = {
  x: 0.12,
  y: 0.12,
  width: 0.76,
  height: 0.76,
};

/** Lissage par défaut — minimal, pour éviter les artefacts sans simplifier le motif. */
export const WORKSHOP_DEFAULT_SMOOTH = 1;

export const DEFAULT_WORKSHOP_CLEANING: WorkshopCleaningSettings = {
  denoise: 0,
  smooth: WORKSHOP_DEFAULT_SMOOTH,
  invert: false,
  autoCrop: true,
  useManualCrop: false,
  manualCrop: null,
  contourFidelity: "center",
};

export interface WorkshopImportResponse {
  ok: boolean;
  sessionId?: string;
  sourceType?: "svg" | "image";
  sourcePreviewUrl?: string;
  preview?: PreviewAssetView;
  error?: string;
  errorCode?: string;
  stage?: string;
  debugMessage?: string;
  warnings?: string[];
  topologyDecision?: TopologyDecision;
  userDecisions?: UserTopologyChoices;
}

export {
  importWorkshopDrawing,
  reprocessWorkshopDrawing,
  reprocessWorkshopContour,
  generateWorkshopPreview,
  type WorkshopCleanResponse,
} from "@/features/workshop/workshop-pipeline-client";
