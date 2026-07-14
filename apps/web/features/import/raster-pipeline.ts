import {
  DEFAULT_MANUAL_CROP,
  DEFAULT_WORKSHOP_CLEANING,
  type WorkshopCleaningSettings,
} from "@/features/workshop/import-workshop-drawing";
import {
  AUTO_CROP_CONFIDENCE_THRESHOLD,
  isHighConfidenceDetection,
  type DrawingBboxDetection,
} from "./detect-drawing-bbox";
import type { ImportPipelineDefinition, ImportUxStep } from "./import-step-types";

export const RASTER_PIPELINE: ImportPipelineDefinition = {
  kind: "raster",
  steps: ["crop", "atelier"],
  suppressedSteps: [],
};

export function rasterPipelineSteps(): ImportUxStep[] {
  return [...RASTER_PIPELINE.steps];
}

/** Confiance élevée → atelier direct ; sinon cropper immédiat (pas de confirmation). */
export function rasterImportStepAfterAnalysis(
  detection: DrawingBboxDetection | null,
): ImportUxStep {
  if (!detection || isHighConfidenceDetection(detection)) {
    return "atelier";
  }
  return "crop";
}

export function rasterImportStepAfterCropValidated(): ImportUxStep {
  return "atelier";
}

export function cleaningSettingsForRasterImport(
  detection?: DrawingBboxDetection | null,
): WorkshopCleaningSettings {
  const manualCrop = detection?.bbox ?? { ...DEFAULT_MANUAL_CROP };
  const autoCrop = detection ? isHighConfidenceDetection(detection) : false;

  return {
    ...DEFAULT_WORKSHOP_CLEANING,
    autoCrop,
    useManualCrop: !autoCrop,
    manualCrop: { ...manualCrop },
  };
}

export function shouldStartRasterPipelineImmediately(
  detection: DrawingBboxDetection | null,
): boolean {
  return Boolean(detection && isHighConfidenceDetection(detection));
}

export function rasterConfidenceThreshold(): number {
  return AUTO_CROP_CONFIDENCE_THRESHOLD;
}
