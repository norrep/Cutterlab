import {
  buildMetricGridLines,
  computeGridEdgeFade,
  resolveMetricGridHalfExtentMm,
  worldSpanInGridCells,
} from "./build-metric-grid-lines";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function assertNear(actual: number, expected: number, message: string): void {
  if (Math.abs(actual - expected) > 0.15) {
    throw new Error(`${message}: expected ~${expected}, got ${actual}`);
  }
}

const unitsPerMm = 0.01;
const cellWorld = 10 * unitsPerMm;

assertNear(worldSpanInGridCells(10 * unitsPerMm, unitsPerMm), 1, "10 mm span");
assertNear(worldSpanInGridCells(80 * unitsPerMm, unitsPerMm), 8, "80 mm span");
assertNear(worldSpanInGridCells(150 * unitsPerMm, unitsPerMm), 15, "150 mm span");
assertNear(worldSpanInGridCells(250 * unitsPerMm, unitsPerMm), 25, "250 mm span");

const grid80 = buildMetricGridLines(
  80 * unitsPerMm,
  80 * unitsPerMm,
  unitsPerMm,
  0.0005,
);
assert(grid80 != null, "grid builds");
assert(
  grid80!.minor.positions.length > grid80!.major.positions.length,
  "more minor than major lines",
);
assert(grid80!.superMajor.positions.length > 0, "100 mm lines present");
assert(
  grid80!.minor.positions.length > grid80!.superMajor.positions.length,
  "more minor than super lines",
);
assert(
  grid80!.minor.vertexFade.length === grid80!.minor.positions.length / 3,
  "fade attribute matches vertices",
);
assertNear(computeGridEdgeFade(0, 0, 1, 1), 1, "fade disabled at center");
assertNear(computeGridEdgeFade(1, 1, 1, 1), 1, "fade disabled at edge");
assertNear(computeGridEdgeFade(1, 1, 1, 1, 0.58, 0.3, true), 0.3, "edge fade when enabled");

const half = resolveMetricGridHalfExtentMm(80, 60, 80);
assert(half.halfWidthMm >= 40, "width half covers object");
assert(half.halfDepthMm >= 30, "depth half covers object");

const objectSpan = 80 * unitsPerMm;
const cellsOccupied = objectSpan / cellWorld;
assertNear(cellsOccupied, 8, "80 mm object ≈ 8 carreaux");

console.log("build-metric-grid-lines.test.ts — all assertions passed");
