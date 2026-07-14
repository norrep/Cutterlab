import type { ImportPipelineDefinition, ImportUxStep } from "./import-step-types";

export const SVG_PIPELINE: ImportPipelineDefinition = {
  kind: "svg",
  steps: ["atelier"],
  suppressedSteps: ["crop"],
};

export const SVG_SUPPRESSED_UX = [
  "crop",
  "cleanup",
  "contrast",
  "vectorization",
  "ai-correction",
] as const;

export function svgPipelineSteps(): ImportUxStep[] {
  return [...SVG_PIPELINE.steps];
}

export function isSvgSuppressedStep(step: ImportUxStep): boolean {
  return SVG_PIPELINE.suppressedSteps.includes(step);
}

export function svgImportStepAfterAnalysis(): ImportUxStep {
  return "atelier";
}

export function isSvgSuppressedUxFeature(feature: (typeof SVG_SUPPRESSED_UX)[number]): boolean {
  return SVG_SUPPRESSED_UX.includes(feature);
}
