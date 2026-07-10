import {
  clampMaxDimensionMmForTool,
  clampSizeCmForTool,
  computeDimensionsFromMaxAndAspect,
  CUTTER_SIZE_BOUNDS,
  formatEstimatedDimensions,
  formatMaxSizeLabel,
  formatMaxSizeLabelFromMm,
  formatMeasureLabelCm,
  formatMeasureLabelMm,
  formatSizeCmDisplay,
  formatWorkshopDimensionsLabel,
  maxDimensionMmFromSizeCm,
  sizeBoundsHintForTool,
  workshopSizeBoundsForTool,
} from "./workshop-types";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function assertEqual<T>(actual: T, expected: T, message: string): void {
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(`${message}: expected ${JSON.stringify(expected)}, got ${JSON.stringify(actual)}`);
  }
}

assert(maxDimensionMmFromSizeCm(10) === 100, "sizeCm 10 → 100 mm max");
assert(maxDimensionMmFromSizeCm(8) === 80, "sizeCm 8 → 80 mm max");

assertEqual(
  computeDimensionsFromMaxAndAspect(100, 2),
  { width: 100, height: 50 },
  "horizontal 2:1 + max 100",
);

assertEqual(
  computeDimensionsFromMaxAndAspect(100, 0.5),
  { width: 50, height: 100 },
  "vertical 1:2 + max 100",
);

assertEqual(
  computeDimensionsFromMaxAndAspect(100, 1),
  { width: 100, height: 100 },
  "square 1:1 + max 100",
);

assert(formatMaxSizeLabel(10) === "≈ 100 mm max", "max size label");
assert(formatMaxSizeLabelFromMm(115) === "≈ 115 mm max", "max size label from mm");
assert(formatEstimatedDimensions(100, 2) === "100 × 50 mm environ", "estimated dimensions label");
assert(formatSizeCmDisplay(10.5) === "10,5 cm", "size cm display with comma");
assert(formatSizeCmDisplay(14) === "14 cm", "size cm display integer");
assert(formatMeasureLabelCm(140) === "14 cm", "preview measure label cm");
assert(formatMeasureLabelMm(140) === "140 mm", "preview measure label mm");

assert(
  formatWorkshopDimensionsLabel({
    workshopSize: {
      maxDimensionMm: 120,
      computedWidthMm: 120,
      computedHeightMm: 84,
      aspectRatio: 120 / 84,
      sizeClass: "MEDIUM",
    },
  }) === "120 × 84 mm environ",
  "dialogue dimensions from manifest",
);

const cutterBounds = workshopSizeBoundsForTool("cutter");
assert(cutterBounds.minMaxDimensionMm === 10, "cutter min 10 mm");
assert(cutterBounds.maxMaxDimensionMm === 250, "cutter max 250 mm");
assert(cutterBounds.minCm === 1, "cutter min 1 cm");
assert(cutterBounds.maxCm === 25, "cutter max 25 cm");

assert(clampSizeCmForTool(0.5, "cutter") === CUTTER_SIZE_BOUNDS.minCm, "clamp below min");
assert(clampSizeCmForTool(30, "cutter") === CUTTER_SIZE_BOUNDS.maxCm, "clamp above max");
assert(clampMaxDimensionMmForTool(5, "cutter") === 10, "clamp mm below min");
assert(clampMaxDimensionMmForTool(300, "cutter") === 250, "clamp mm above max");

assert(
  sizeBoundsHintForTool("cutter") === "Les emporte-pièces peuvent mesurer entre 1 cm et 25 cm.",
  "cutter bounds hint",
);

console.info("workshop-size.test.ts OK");
