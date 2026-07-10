import * as THREE from "three";
import { ATELIER_REVEAL_CONFIG } from "@/features/workshop/atelier-reveal/atelier-reveal-config";

export interface FadedLineSet {
  positions: Float32Array;
  vertexFade: Float32Array;
}

export interface MetricGridLines {
  minor: FadedLineSet;
  major: FadedLineSet;
  superMajor: FadedLineSet;
}

type GridTier = "minor" | "major" | "super";

function pushFadedSegment(
  target: { positions: number[]; fade: number[] },
  a: THREE.Vector3,
  b: THREE.Vector3,
  fadeA: number,
  fadeB: number,
): void {
  target.positions.push(a.x, a.y, a.z, b.x, b.y, b.z);
  target.fade.push(fadeA, fadeB);
}

function resolveGridTier(
  index: number,
  majorEvery: number,
  superEvery: number,
): GridTier {
  if (index % superEvery === 0) return "super";
  if (index % majorEvery === 0) return "major";
  return "minor";
}

/** Fondu radial — lisible autour de l'objet, atténué vers les bords. */
export function computeGridEdgeFade(
  x: number,
  z: number,
  halfWidthWorld: number,
  halfDepthWorld: number,
  innerRatio = ATELIER_REVEAL_CONFIG.gridFadeInnerRatio,
  edgeFactor = ATELIER_REVEAL_CONFIG.gridFadeEdgeFactor,
  enabled = ATELIER_REVEAL_CONFIG.gridFadeEnabled,
): number {
  if (!enabled) return 1;

  const nx = halfWidthWorld > 0 ? Math.abs(x) / halfWidthWorld : 0;
  const nz = halfDepthWorld > 0 ? Math.abs(z) / halfDepthWorld : 0;
  const edgeProximity = Math.max(nx, nz);

  if (edgeProximity <= innerRatio) return 1;

  const edgeT = (edgeProximity - innerRatio) / (1 - innerRatio);
  return 1 - edgeT * (1 - edgeFactor);
}

function finalizeLineSet(
  positions: number[],
  fade: number[],
): FadedLineSet {
  return {
    positions: new Float32Array(positions),
    vertexFade: new Float32Array(fade),
  };
}

/** Demi-étendue plateau (mm) — alignée sur la plus grande dimension visible. */
export function resolveMetricGridHalfExtentMm(
  widthMm: number,
  depthMm: number,
  maxDimensionMm: number,
  paddingMm = ATELIER_REVEAL_CONFIG.gridPaddingMm,
  minorMm = ATELIER_REVEAL_CONFIG.gridMinorMm,
): { halfWidthMm: number; halfDepthMm: number } {
  const safeMinor = Math.max(minorMm, 1);
  const spanWidth = Math.max(widthMm, maxDimensionMm, safeMinor);
  const spanDepth = Math.max(depthMm, maxDimensionMm, safeMinor);

  const halfWidthMm =
    Math.ceil((spanWidth / 2 + paddingMm) / safeMinor) * safeMinor;
  const halfDepthMm =
    Math.ceil((spanDepth / 2 + paddingMm) / safeMinor) * safeMinor;

  return { halfWidthMm, halfDepthMm };
}

/**
 * Grille métrique — 1 carreau = 10 × 10 mm réels (monde Three.js).
 * Hiérarchie 10 / 50 / 100 mm, fondu vers les bords, sans chiffres.
 */
export function buildMetricGridLines(
  halfWidthWorld: number,
  halfDepthWorld: number,
  unitsPerMm: number,
  tableY: number,
  minorMm: number = ATELIER_REVEAL_CONFIG.gridMinorMm,
  majorMm: number = ATELIER_REVEAL_CONFIG.gridMajorMm,
  superMm: number = ATELIER_REVEAL_CONFIG.gridSuperMm,
): MetricGridLines | null {
  if (unitsPerMm <= 0 || halfWidthWorld <= 0 || halfDepthWorld <= 0) {
    return null;
  }

  const cellWorld = minorMm * unitsPerMm;
  const majorEvery = Math.max(1, Math.round(majorMm / minorMm));
  const superEvery = Math.max(1, Math.round(superMm / minorMm));

  const x0 = -halfWidthWorld;
  const x1 = halfWidthWorld;
  const z0 = -halfDepthWorld;
  const z1 = halfDepthWorld;

  const cols = Math.ceil((halfWidthWorld * 2) / cellWorld);
  const rows = Math.ceil((halfDepthWorld * 2) / cellWorld);

  const minor = { positions: [] as number[], fade: [] as number[] };
  const major = { positions: [] as number[], fade: [] as number[] };
  const superMajor = { positions: [] as number[], fade: [] as number[] };

  const buckets = { minor, major, super: superMajor } as const;

  for (let i = 0; i <= cols; i += 1) {
    const x = x0 + i * cellWorld;
    const tier = resolveGridTier(i, majorEvery, superEvery);
    const a = new THREE.Vector3(x, tableY, z0);
    const b = new THREE.Vector3(x, tableY, z1);
    pushFadedSegment(
      buckets[tier],
      a,
      b,
      computeGridEdgeFade(x, z0, halfWidthWorld, halfDepthWorld),
      computeGridEdgeFade(x, z1, halfWidthWorld, halfDepthWorld),
    );
  }

  for (let j = 0; j <= rows; j += 1) {
    const z = z0 + j * cellWorld;
    const tier = resolveGridTier(j, majorEvery, superEvery);
    const a = new THREE.Vector3(x0, tableY, z);
    const b = new THREE.Vector3(x1, tableY, z);
    pushFadedSegment(
      buckets[tier],
      a,
      b,
      computeGridEdgeFade(x0, z, halfWidthWorld, halfDepthWorld),
      computeGridEdgeFade(x1, z, halfWidthWorld, halfDepthWorld),
    );
  }

  return {
    minor: finalizeLineSet(minor.positions, minor.fade),
    major: finalizeLineSet(major.positions, major.fade),
    superMajor: finalizeLineSet(superMajor.positions, superMajor.fade),
  };
}

/** Nombre de carreaux couverts par une dimension monde. */
export function worldSpanInGridCells(
  spanWorld: number,
  unitsPerMm: number,
  minorMm: number = ATELIER_REVEAL_CONFIG.gridMinorMm,
): number {
  if (unitsPerMm <= 0 || minorMm <= 0) return 0;
  const cellWorld = minorMm * unitsPerMm;
  return spanWorld / cellWorld;
}
