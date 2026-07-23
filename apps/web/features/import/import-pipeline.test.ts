import {
  analyzeDrawingBboxFromImageData,
  AUTO_CROP_CONFIDENCE_THRESHOLD,
  detectDrawingBboxFromImageData,
  isHighConfidenceDetection,
} from "./detect-drawing-bbox";
import {
  inferSourceTypeFromFileName,
  isRasterImportAwaitingValidation,
  resolveImportFlowPhase,
  resolveImportStepAfterAnalysis,
  resolveImportStepAfterCropValidated,
  routeImportAfterAnalysis,
  shouldOfferDrawingCorrection,
  shouldShowImportCropStep,
} from "./resolve-import-pipeline";
import { isSvgSuppressedStep, isSvgSuppressedUxFeature } from "./svg-pipeline";
import { rasterPipelineSteps } from "./raster-pipeline";
import { svgPipelineSteps } from "./svg-pipeline";
import { createDefaultWorkshopDraft } from "@/features/workshop/workshop-types";
import { DEFAULT_WORKSHOP_CLEANING } from "@/features/workshop/import-workshop-drawing";
import { applyCropResize } from "@/features/workshop/manual-crop-layout";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function createCanvas(width: number, height: number, draw: (set: (x: number, y: number) => void) => void) {
  const data = new Uint8ClampedArray(width * height * 4);
  for (let i = 0; i < data.length; i += 4) {
    data[i] = 255;
    data[i + 1] = 255;
    data[i + 2] = 255;
    data[i + 3] = 255;
  }
  const set = (x: number, y: number) => {
    if (x < 0 || y < 0 || x >= width || y >= height) return;
    const idx = (y * width + x) * 4;
    data[idx] = 10;
    data[idx + 1] = 10;
    data[idx + 2] = 10;
    data[idx + 3] = 255;
  };
  draw(set);
  return { data, width, height };
}

function fillRect(
  set: (x: number, y: number) => void,
  x0: number,
  y0: number,
  x1: number,
  y1: number,
) {
  for (let y = y0; y <= y1; y += 1) {
    for (let x = x0; x <= x1; x += 1) {
      set(x, y);
    }
  }
}

function near(a: number, b: number, tolerance = 0.12): boolean {
  return Math.abs(a - b) <= tolerance;
}

// --- Pipeline kind ---
assert(resolveImportStepAfterAnalysis("svg") === "atelier", "svg kind");
assert(
  resolveImportStepAfterAnalysis("image", {
    bbox: { x: 0.2, y: 0.2, width: 0.5, height: 0.5 },
    confidence: 0.3,
    reason: "test",
    reasons: ["test"],
    componentCount: 1,
  }) === "crop",
  "raster low conf opens cropper directly",
);

assert(JSON.stringify(rasterPipelineSteps()) === JSON.stringify(["crop", "atelier"]), "raster steps");
assert(JSON.stringify(svgPipelineSteps()) === JSON.stringify(["atelier"]), "svg steps");
assert(isSvgSuppressedStep("crop"), "svg suppresses crop");
assert(isSvgSuppressedUxFeature("vectorization"), "svg suppresses vectorization");

// --- SVG import → direct atelier ---
assert(
  routeImportAfterAnalysis("svg").step === "atelier" &&
    routeImportAfterAnalysis("svg").startPipeline === true,
  "svg lands in atelier with pipeline",
);
assert(!shouldOfferDrawingCorrection("svg", "atelier"), "svg never offers correction");

// --- Perfect detection → no crop ---
const perfect = createCanvas(200, 200, (set) => fillRect(set, 70, 70, 130, 130));
const perfectDetection = detectDrawingBboxFromImageData(perfect.data, perfect.width, perfect.height);
assert(isHighConfidenceDetection(perfectDetection), "perfect detection high confidence");
assert(resolveImportStepAfterAnalysis("image", perfectDetection) === "atelier", "perfect detection skips crop");
assert(routeImportAfterAnalysis("image", perfectDetection).startPipeline === true, "perfect starts pipeline");

// --- Two drawings → bbox englobe, pipeline only if threshold met ---
const dual = createCanvas(240, 200, (set) => {
  fillRect(set, 20, 60, 70, 120);
  fillRect(set, 150, 60, 210, 120);
});
const dualDetection = detectDrawingBboxFromImageData(dual.data, dual.width, dual.height);
assert(dualDetection.componentCount >= 2, "two drawings detected as multiple components");
assert(dualDetection.bbox.width > 0.55, "dual bbox spans both shapes");
assert(
  resolveImportStepAfterAnalysis("image", dualDetection) === "crop" ||
    resolveImportStepAfterAnalysis("image", dualDetection) === "atelier",
  "dual resolves to crop or auto depending on score",
);

// --- Near edge → cropper direct ---
const edge = createCanvas(200, 200, (set) => fillRect(set, 2, 80, 42, 120));
const edgeDetection = detectDrawingBboxFromImageData(edge.data, edge.width, edge.height);
assert(edgeDetection.confidence < AUTO_CROP_CONFIDENCE_THRESHOLD, "near edge low confidence");
assert(resolveImportStepAfterAnalysis("image", edgeDetection) === "crop", "near edge → crop");

// --- Complex background → cropper direct ---
const noisy = createCanvas(200, 200, (set) => {
  for (let y = 0; y < 200; y += 3) {
    for (let x = 0; x < 200; x += 3) {
      if ((x + y) % 7 === 0) set(x, y);
    }
  }
  fillRect(set, 85, 85, 115, 115);
});
const noisyDetection = detectDrawingBboxFromImageData(noisy.data, noisy.width, noisy.height);
assert(noisyDetection.confidence < AUTO_CROP_CONFIDENCE_THRESHOLD, "complex background low confidence");
assert(resolveImportStepAfterAnalysis("image", noisyDetection) === "crop", "noisy → crop");

// --- Decentered but visible ---
const decentered = createCanvas(220, 200, (set) => fillRect(set, 130, 50, 190, 150));
const decenteredDetection = detectDrawingBboxFromImageData(
  decentered.data,
  decentered.width,
  decentered.height,
);
assert(near(decenteredDetection.bbox.x, 0.55, 0.2), "decentered bbox follows content");

// --- Transparent PNG bbox uses alpha ---
const transparent = createCanvas(160, 160, () => {});
for (let y = 50; y <= 110; y += 1) {
  for (let x = 50; x <= 110; x += 1) {
    const idx = (y * 160 + x) * 4;
    transparent.data[idx] = 0;
    transparent.data[idx + 1] = 0;
    transparent.data[idx + 2] = 0;
    transparent.data[idx + 3] = 255;
  }
}
const transparentDetection = detectDrawingBboxFromImageData(
  transparent.data,
  transparent.width,
  transparent.height,
);
assert(transparentDetection.bbox.width < 0.55, "transparent png bbox around ink");

// --- Crop overlay ---
assert(
  shouldShowImportCropStep({
    ...createDefaultWorkshopDraft(),
    sourceType: "image",
    importStep: "crop",
    importStatus: "ready",
    analysisReady: true,
    topologyDecision: null,
    cleaning: { ...DEFAULT_WORKSHOP_CLEANING, useManualCrop: false, manualCrop: null },
  }),
  "crop overlay shown",
);

// --- No loading before validation ---
assert(isRasterImportAwaitingValidation("crop"), "crop awaits validation");
assert(!isRasterImportAwaitingValidation("atelier"), "atelier does not await");
assert(
  routeImportAfterAnalysis("image", perfectDetection).startPipeline === true,
  "pipeline starts only after auto approval",
);
assert(
  routeImportAfterAnalysis("image", edgeDetection).startPipeline === false,
  "pipeline blocked before crop validation",
);
assert(
  routeImportAfterAnalysis("image", perfectDetection).startPipeline === true,
  "pipeline starts only after auto approval",
);

// --- Raster import does not require preview payload (staged session) ---
assert(
  routeImportAfterAnalysis("image", edgeDetection).step === "crop",
  "staged raster with low confidence opens crop before any preview",
);

// --- Flow phases ---
assert(
  resolveImportFlowPhase({
    sourceType: "image",
    importStatus: "analyzing",
    importStep: "atelier",
    analysisReady: false,
    pipelineStatus: "idle",
  }) === "analyzing",
  "analyzing phase",
);
assert(
  resolveImportFlowPhase({
    sourceType: "image",
    importStatus: "ready",
    importStep: "crop",
    analysisReady: true,
    pipelineStatus: "idle",
  }) === "crop_required",
  "crop required phase",
);

// --- SVG ↔ PNG switch ---
assert(
  resolveImportStepAfterAnalysis(inferSourceTypeFromFileName("photo.png"), {
    bbox: { x: 0.1, y: 0.1, width: 0.8, height: 0.8 },
    confidence: 0.5,
    reason: "test",
    reasons: ["test"],
    componentCount: 1,
  }) === "crop",
  "switch to png → crop when low confidence",
);
assert(
  resolveImportStepAfterAnalysis(inferSourceTypeFromFileName("logo.svg")) === "atelier",
  "switch to svg → atelier",
);

assert(resolveImportStepAfterCropValidated() === "atelier", "crop validated → atelier");

// --- Eight crop handles ---
const base = { x: 0.2, y: 0.2, width: 0.4, height: 0.4 };
assert(applyCropResize("resize-se", base, 0.05, 0.05).width > base.width, "se handle grows width");
assert(applyCropResize("resize-nw", base, -0.05, -0.05).x < base.x, "nw handle moves x");
assert(applyCropResize("resize-ne", base, 0.05, -0.05).y < base.y, "ne handle moves y");
assert(applyCropResize("resize-sw", base, -0.05, 0.05).height > base.height, "sw handle grows height");
assert(applyCropResize("resize-n", base, 0, -0.05).height > base.height, "n handle grows height");
assert(applyCropResize("resize-s", base, 0, 0.05).height > base.height, "s handle grows height");
assert(applyCropResize("resize-w", base, -0.05, 0).width > base.width, "w handle grows width");
assert(applyCropResize("resize-e", base, 0.05, 0).width > base.width, "e handle grows width");

// --- Debug analysis exposes mask ---
const analysis = analyzeDrawingBboxFromImageData(perfect.data, perfect.width, perfect.height);
assert(analysis.mask.some((value) => value === 1), "mask contains ink");
assert(analysis.rawBbox != null, "raw bbox present");

console.info("import-pipeline.test.ts OK");
