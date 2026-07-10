import { buildMetricGridLabels } from "./build-metric-grid-labels";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const unitsPerMm = 0.01;
const halfWorld = 1.1; // 110 mm half → 50..100 visible, 150+ out of range

const centeredObject = buildMetricGridLabels({
  halfWidthWorld: halfWorld,
  halfDepthWorld: halfWorld,
  unitsPerMm,
  footprintMinX: -0.4,
  footprintMaxX: 0.4,
  footprintMinZ: -0.3,
  footprintMaxZ: 0.3,
});

assert(centeredObject != null, "labels build");
const texts = centeredObject!.labels.map((label) => label.text);
assert(texts.includes("50"), "50 marker");
assert(texts.includes("100"), "100 marker");
assert(!texts.includes("150"), "150 hidden when plateau too small");

const bandWorld = 11 * unitsPerMm;
const negBandZ = -halfWorld + bandWorld;
const posBandZ = halfWorld - bandWorld;
const negBandX = -halfWorld + bandWorld;
const posBandX = halfWorld - bandWorld;

const allOnBands = centeredObject!.labels.every((label) => {
  const onXBand =
    Math.abs(label.z - negBandZ) < 0.0001 || Math.abs(label.z - posBandZ) < 0.0001;
  const onZBand =
    Math.abs(label.x - negBandX) < 0.0001 || Math.abs(label.x - posBandX) < 0.0001;
  return onXBand || onZBand;
});
assert(allOnBands, "labels stay on plateau bands");

const largePlateau = buildMetricGridLabels({
  halfWidthWorld: 2.5,
  halfDepthWorld: 2.5,
  unitsPerMm,
  footprintMinX: -0.4,
  footprintMaxX: 0.4,
  footprintMinZ: -0.3,
  footprintMaxZ: 0.3,
});
assert(largePlateau != null, "large labels build");
const largeTexts = new Set(largePlateau!.labels.map((label) => label.text));
assert(largeTexts.has("50"), "large 50");
assert(largeTexts.has("100"), "large 100");
assert(largeTexts.has("150"), "large 150");
assert(largeTexts.has("200"), "large 200");
assert(largeTexts.has("250"), "large 250");

console.log("build-metric-grid-labels.test.ts — all assertions passed");
