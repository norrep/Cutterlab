import {
  alignPreviewWorkshopSize,
  isDisplayableWorkshopPreview,
  resolveWorkshopDisplayPreview,
  shouldRecoverWorkshopPipeline,
} from "./workshop-preview-display";
import {
  confirmRasterCrop,
  createRasterCropState,
  FULL_IMAGE_CROP,
} from "./raster-crop-state";
import {
  formatWorkshopDimensionsLabel,
  maxDimensionMmFromSizeCm,
} from "./workshop-types";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const basePreview = {
  fixtureId: "test",
  modelUrl: "/preview/sessions/abc/model.glb",
  workshopSize: {
    maxDimensionMm: 120,
    computedWidthMm: 120,
    computedHeightMm: 60,
    aspectRatio: 2,
    sizeClass: "MEDIUM" as const,
  },
} as PreviewAssetView;

// --- Taille physique alignée sur choix utilisateur ---
for (const sizeCm of [4, 8, 15]) {
  const targetMm = maxDimensionMmFromSizeCm(sizeCm);
  const aligned = alignPreviewWorkshopSize(basePreview, targetMm);
  assert(
    aligned.workshopSize?.maxDimensionMm === targetMm,
    `crop regen keeps user max ${targetMm}mm for ${sizeCm}cm`,
  );
}

assert(
  formatWorkshopDimensionsLabel({
    workshopSize: { maxDimensionMm: 120, computedWidthMm: 120, computedHeightMm: 60, aspectRatio: 2, sizeClass: "MEDIUM" },
    maxDimensionMm: 80,
    aspectRatio: 2,
    preferUserMaxDimension: true,
  }) === "80 × 40 mm environ",
  "UI dimensions follow user mm not manifest drift",
);

// --- Preview affichable uniquement après GLB ---
assert(!isDisplayableWorkshopPreview(null, 0), "null not displayable");
assert(!isDisplayableWorkshopPreview(basePreview, 0), "revision 0 not displayable");
assert(isDisplayableWorkshopPreview(basePreview, 1), "revision 1 displayable");

assert(
  resolveWorkshopDisplayPreview({
    lastValidPreview: basePreview,
    preview: basePreview,
    previewRevision: 0,
    lastAppliedCleaning: null,
    sourceType: "image",
  }) === null,
  "raster revision 0 without cleaning stays hidden",
);
assert(
  resolveWorkshopDisplayPreview({
    lastValidPreview: basePreview,
    preview: basePreview,
    previewRevision: 1,
    lastAppliedCleaning: null,
    sourceType: "image",
  })?.modelUrl?.includes("model.glb"),
  "raster revision 1 shows GLB",
);
assert(
  resolveWorkshopDisplayPreview({
    lastValidPreview: basePreview,
    preview: basePreview,
    previewRevision: 0,
    lastAppliedCleaning: null,
    sourceType: "svg",
  })?.modelUrl?.includes("model.glb"),
  "svg import shows GLB even at revision 0",
);

const rasterAwaitingGlb = {
  hasDrawing: true,
  importSessionId: "abc",
  importStatus: "ready" as const,
  analysisReady: true,
  importStep: "atelier" as const,
  pipelineStatus: "ready" as const,
  lastValidPreview: null,
  preview: null,
  previewRevision: 0,
  lastAppliedCleaning: null,
  sourceType: "image" as const,
};
assert(shouldRecoverWorkshopPipeline(rasterAwaitingGlb), "raster without GLB recovers on workshop");
assert(
  !shouldRecoverWorkshopPipeline({
    ...rasterAwaitingGlb,
    importStep: "crop",
  }),
  "crop step waits for validation before recovery",
);
assert(
  !shouldRecoverWorkshopPipeline({
    ...rasterAwaitingGlb,
    lastValidPreview: basePreview,
    preview: basePreview,
    previewRevision: 1,
    lastAppliedCleaning: { denoise: 0, smooth: 1, invert: false, autoCrop: true, useManualCrop: false, manualCrop: null, contourFidelity: "center" },
  }),
  "no recovery when display preview exists",
);

// --- Raster crop state repère source ---
const cropState = createRasterCropState({
  sourceImageWidth: 1200,
  sourceImageHeight: 800,
  crop: { x: 0.2, y: 0.1, width: 0.5, height: 0.6 },
  autoDetectedCrop: { x: 0.25, y: 0.15, width: 0.4, height: 0.5 },
});
const confirmed = confirmRasterCrop(cropState, { x: 0.3, y: 0.2, width: 0.4, height: 0.45 });
assert(confirmed.confirmed, "crop confirmed");
assert(confirmed.crop.x === 0.3, "crop coords preserved in source space");
assert(confirmed.sourceImageWidth === 1200, "source width preserved");
assert(FULL_IMAGE_CROP.width === 1, "full image crop spans width");

console.info("workshop-crop-preview.test.ts OK");
