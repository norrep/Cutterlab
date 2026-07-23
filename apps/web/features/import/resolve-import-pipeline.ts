import type { WorkshopDraft } from "@/features/workshop/workshop-types";
import type { WorkshopPreviewPipelineStatus } from "@/features/workshop/import-workshop-drawing";
import type { DrawingBboxDetection } from "./detect-drawing-bbox";
import {
  rasterImportStepAfterAnalysis,
  rasterImportStepAfterCropValidated,
  RASTER_PIPELINE,
  shouldStartRasterPipelineImmediately,
} from "./raster-pipeline";
import { svgImportStepAfterAnalysis, SVG_PIPELINE } from "./svg-pipeline";
import type { TopologyDecision } from "./topology-decision";
import { isManualCropConfirmed } from "./topology-decision";
import type { ImportFlowPhase, ImportPipelineKind, ImportUxStep } from "./import-step-types";

export type WorkshopSourceType = WorkshopDraft["sourceType"];

export interface ImportRouteResult {
  step: ImportUxStep;
  startPipeline: boolean;
}

/** Router central — plus de if(svg) dispersés dans l'UI. */
export function routeImportAfterAnalysis(
  sourceType: WorkshopSourceType,
  detection?: DrawingBboxDetection | null,
): ImportRouteResult {
  if (sourceType === "svg") {
    return { step: svgImportStepAfterAnalysis(), startPipeline: true };
  }

  if (sourceType === "image") {
    const step = rasterImportStepAfterAnalysis(detection ?? null);
    return {
      step,
      startPipeline: shouldStartRasterPipelineImmediately(detection ?? null),
    };
  }

  return { step: "atelier", startPipeline: false };
}

export function resolveImportPipelineKind(
  sourceType: WorkshopSourceType,
): ImportPipelineKind | null {
  if (sourceType === "svg") return "svg";
  if (sourceType === "image") return "raster";
  return null;
}

export function resolveImportPipelineDefinition(sourceType: WorkshopSourceType) {
  const kind = resolveImportPipelineKind(sourceType);
  if (kind === "svg") return SVG_PIPELINE;
  if (kind === "raster") return RASTER_PIPELINE;
  return null;
}

export function resolveImportStepAfterAnalysis(
  sourceType: WorkshopSourceType,
  detection?: DrawingBboxDetection | null,
): ImportUxStep {
  return routeImportAfterAnalysis(sourceType, detection).step;
}

export function resolveImportStepAfterCropValidated(): ImportUxStep {
  return rasterImportStepAfterCropValidated();
}

export function shouldShowImportCropStep(draft: Pick<
  WorkshopDraft,
  "sourceType" | "importStep" | "importStatus" | "analysisReady" | "topologyDecision" | "cleaning"
>): boolean {
  if (draft.sourceType !== "image") return false;
  if (!draft.analysisReady || draft.importStatus !== "ready") return false;
  if (draft.importStep !== "crop") return false;
  return !isManualCropConfirmed(draft.cleaning);
}

export function shouldShowImportVerifyStep(draft: Pick<
  WorkshopDraft,
  "importStep" | "importStatus" | "analysisReady" | "topologyDecision" | "cleaning"
>): boolean {
  if (draft.importStep !== "verify") return false;
  if (!draft.analysisReady || draft.importStatus !== "ready") return false;
  const topology = draft.topologyDecision;
  if (!topology) return false;
  const cropPending = Boolean(topology.needsCrop) && !isManualCropConfirmed(draft.cleaning);
  if (cropPending) return true;
  return Boolean(topology.needsUserConfirmation);
}

export function importStepAfterTopology(input: {
  currentStep: ImportUxStep;
  topology: Pick<
    TopologyDecision,
    "needsCrop" | "needsUserConfirmation"
  > | null | undefined;
  hasUserChoices: boolean;
  cleaning?: Pick<WorkshopDraft["cleaning"], "useManualCrop" | "manualCrop">;
}): ImportUxStep {
  const cropPending =
    Boolean(input.topology?.needsCrop) &&
    !isManualCropConfirmed(input.cleaning ?? {});
  if (input.currentStep === "crop" && cropPending) return "crop";
  if (cropPending) {
    if (input.topology?.needsUserConfirmation && !input.hasUserChoices) {
      return "verify";
    }
    return "crop";
  }
  if (input.topology?.needsUserConfirmation && !input.hasUserChoices) {
    return "verify";
  }
  return "atelier";
}

export function isRasterImportAwaitingValidation(importStep: ImportUxStep): boolean {
  return importStep === "crop" || importStep === "verify";
}

export function shouldOfferDrawingCorrection(
  sourceType: WorkshopSourceType,
  importStep: ImportUxStep,
): boolean {
  if (sourceType !== "image") return false;
  return importStep === "atelier";
}

export function inferSourceTypeFromFileName(fileName: string): "svg" | "image" | null {
  const lower = fileName.toLowerCase();
  if (lower.endsWith(".svg")) return "svg";
  if (/\.(png|jpe?g|webp)$/.test(lower)) return "image";
  return null;
}

/** Phase logique dérivée pour debug et tests. */
export function resolveImportFlowPhase(input: {
  sourceType: WorkshopSourceType;
  importStatus: WorkshopDraft["importStatus"];
  importStep: ImportUxStep;
  analysisReady: boolean;
  pipelineStatus: WorkshopPreviewPipelineStatus;
  confidence?: number | null;
}): ImportFlowPhase {
  if (input.importStatus === "analyzing" || input.importStatus === "uploading") {
    return "analyzing";
  }
  if (!input.analysisReady || input.importStatus !== "ready") {
    return "idle";
  }
  if (input.sourceType === "svg") {
    return input.pipelineStatus === "idle" ? "auto_approved" : "processing";
  }
  if (input.importStep === "crop") {
    return "crop_required";
  }
  if (input.importStep === "verify") {
    return "crop_confirmed";
  }
  if (
    input.pipelineStatus === "cleaning" ||
    input.pipelineStatus === "waitingForPreview" ||
    input.pipelineStatus === "generatingPreview"
  ) {
    return input.importStep === "atelier" ? "processing" : "crop_confirmed";
  }
  if (input.importStep === "atelier") {
    const conf = input.confidence ?? 0;
    if (conf >= 0.85) return "workshop";
    return "crop_confirmed";
  }
  return "idle";
}

export function isImportAnalyzing(importStatus: WorkshopDraft["importStatus"]): boolean {
  return importStatus === "analyzing" || importStatus === "uploading";
}
