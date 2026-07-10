import { ATELIER_REVEAL_CONFIG } from "@/features/workshop/atelier-reveal/atelier-reveal-config";

export interface MetricGridLabel {
  text: string;
  x: number;
  z: number;
}

export interface MetricGridLabelLayout {
  labels: MetricGridLabel[];
}

export interface BuildMetricGridLabelsInput {
  halfWidthWorld: number;
  halfDepthWorld: number;
  unitsPerMm: number;
  footprintMinX: number;
  footprintMaxX: number;
  footprintMinZ: number;
  footprintMaxZ: number;
  intervalMm?: number;
  maxMm?: number;
  bandMm?: number;
  objectMarginMm?: number;
  labelSizeMm?: number;
}

function rangeOverlaps(
  slot: number,
  halfExtent: number,
  objMin: number,
  objMax: number,
  margin: number,
): boolean {
  return (
    slot + halfExtent + margin > objMin && slot - halfExtent - margin < objMax
  );
}

function pickLabelSlot(
  negativeEdge: number,
  positiveEdge: number,
  objMin: number,
  objMax: number,
  halfExtent: number,
  margin: number,
): number {
  const negativeFits = !rangeOverlaps(
    negativeEdge,
    halfExtent,
    objMin,
    objMax,
    margin,
  );
  const positiveFits = !rangeOverlaps(
    positiveEdge,
    halfExtent,
    objMin,
    objMax,
    margin,
  );

  if (negativeFits) return negativeEdge;
  if (positiveFits) return positiveEdge;
  return negativeEdge;
}

function markerValues(
  halfExtentMm: number,
  intervalMm: number,
  maxMm: number,
): number[] {
  const values: number[] = [];
  for (let mm = intervalMm; mm <= maxMm; mm += intervalMm) {
    if (mm <= halfExtentMm + 0.001) {
      values.push(mm);
    }
  }
  return values;
}

function labelOverlapsFootprint(
  x: number,
  z: number,
  halfLabelWorld: number,
  marginWorld: number,
  footprintMinX: number,
  footprintMaxX: number,
  footprintMinZ: number,
  footprintMaxZ: number,
): boolean {
  return (
    x + halfLabelWorld + marginWorld > footprintMinX &&
    x - halfLabelWorld - marginWorld < footprintMaxX &&
    z + halfLabelWorld + marginWorld > footprintMinZ &&
    z - halfLabelWorld - marginWorld < footprintMaxZ
  );
}

function pushAxisLabels(
  target: MetricGridLabel[],
  axis: "x" | "z",
  markers: number[],
  slot: number,
  unitsPerMm: number,
  halfExtentWorld: number,
  footprintMinX: number,
  footprintMaxX: number,
  footprintMinZ: number,
  footprintMaxZ: number,
  halfLabelWorld: number,
  marginWorld: number,
): void {
  for (const mm of markers) {
    const offset = mm * unitsPerMm;
    const positions =
      offset <= halfExtentWorld + 0.000001 ? [-offset, offset] : [];

    for (const coord of positions) {
      const x = axis === "x" ? coord : slot;
      const z = axis === "x" ? slot : coord;

      if (
        labelOverlapsFootprint(
          x,
          z,
          halfLabelWorld,
          marginWorld,
          footprintMinX,
          footprintMaxX,
          footprintMinZ,
          footprintMaxZ,
        )
      ) {
        continue;
      }

      target.push({ text: String(mm), x, z });
    }
  }
}

/**
 * Repères 50 / 100 / 150… imprimés sur le tapis, le long des axes du plateau.
 * Hors empreinte objet — jamais de cote flottante.
 */
export function buildMetricGridLabels(
  input: BuildMetricGridLabelsInput,
): MetricGridLabelLayout | null {
  const {
    halfWidthWorld,
    halfDepthWorld,
    unitsPerMm,
    footprintMinX,
    footprintMaxX,
    footprintMinZ,
    footprintMaxZ,
    intervalMm = ATELIER_REVEAL_CONFIG.gridLabelIntervalMm,
    maxMm = ATELIER_REVEAL_CONFIG.gridLabelMaxMm,
    bandMm = ATELIER_REVEAL_CONFIG.gridLabelBandMm,
    objectMarginMm = ATELIER_REVEAL_CONFIG.gridLabelObjectMarginMm,
    labelSizeMm = ATELIER_REVEAL_CONFIG.gridLabelSizeMm,
  } = input;

  if (unitsPerMm <= 0 || halfWidthWorld <= 0 || halfDepthWorld <= 0) {
    return null;
  }

  const halfWidthMm = halfWidthWorld / unitsPerMm;
  const halfDepthMm = halfDepthWorld / unitsPerMm;
  const bandWorld = bandMm * unitsPerMm;
  const marginWorld = objectMarginMm * unitsPerMm;
  const halfLabelWorld = (labelSizeMm * unitsPerMm) / 2;

  const xMarkers = markerValues(halfWidthMm, intervalMm, maxMm);
  const zMarkers = markerValues(halfDepthMm, intervalMm, maxMm);

  const xSlot = pickLabelSlot(
    -halfDepthWorld + bandWorld,
    halfDepthWorld - bandWorld,
    footprintMinZ,
    footprintMaxZ,
    halfLabelWorld,
    marginWorld,
  );
  const zSlot = pickLabelSlot(
    -halfWidthWorld + bandWorld,
    halfWidthWorld - bandWorld,
    footprintMinX,
    footprintMaxX,
    halfLabelWorld,
    marginWorld,
  );

  const labels: MetricGridLabel[] = [];

  pushAxisLabels(
    labels,
    "x",
    xMarkers,
    xSlot,
    unitsPerMm,
    halfWidthWorld,
    footprintMinX,
    footprintMaxX,
    footprintMinZ,
    footprintMaxZ,
    halfLabelWorld,
    marginWorld,
  );
  pushAxisLabels(
    labels,
    "z",
    zMarkers,
    zSlot,
    unitsPerMm,
    halfDepthWorld,
    footprintMinX,
    footprintMaxX,
    footprintMinZ,
    footprintMaxZ,
    halfLabelWorld,
    marginWorld,
  );

  return { labels };
}
