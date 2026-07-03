import * as THREE from "three";
import { VIEWER_MODEL } from "@/features/product-viewer/config/viewer-config";

export interface CuttingZoneSplitResult {
  geometry: THREE.BufferGeometry;
  zone: THREE.BufferGeometry | null;
  hasZone: boolean;
}

type Vec3 = [number, number, number];

function readViewerUnitsPerMm(geometry: THREE.BufferGeometry): number | null {
  const scale = geometry.userData.viewerUnitsPerMm;
  return typeof scale === "number" && Number.isFinite(scale) && scale > 0 ? scale : null;
}

/** Hauteur normalisée de la zone de coupe (1 mm par défaut). */
export function cuttingZoneHeightInModelUnits(geometry: THREE.BufferGeometry): number {
  const unitsPerMm = readViewerUnitsPerMm(geometry);
  if (unitsPerMm) {
    return unitsPerMm * VIEWER_MODEL.cuttingZoneMm;
  }

  geometry.computeBoundingBox();
  const box = geometry.boundingBox;
  if (!box) return 0.012;

  const height = Math.max(box.max.y - box.min.y, 0.001);
  return Math.min(height * 0.1, height * 0.35);
}

function isAbove(v: Vec3, thresholdY: number): boolean {
  return v[1] >= thresholdY;
}

function intersectEdge(a: Vec3, b: Vec3, thresholdY: number): Vec3 {
  const dy = b[1] - a[1];
  if (Math.abs(dy) < 1e-9) return [a[0], thresholdY, a[2]];
  const t = (thresholdY - a[1]) / dy;
  return [
    a[0] + t * (b[0] - a[0]),
    thresholdY,
    a[2] + t * (b[2] - a[2]),
  ];
}

function clipTriangleAtY(
  a: Vec3,
  b: Vec3,
  c: Vec3,
  thresholdY: number,
): { zone: Vec3[][]; body: Vec3[][] } {
  const aboveA = isAbove(a, thresholdY);
  const aboveB = isAbove(b, thresholdY);
  const aboveC = isAbove(c, thresholdY);
  const count = Number(aboveA) + Number(aboveB) + Number(aboveC);

  if (count === 3) return { zone: [[a, b, c]], body: [] };
  if (count === 0) return { zone: [], body: [[a, b, c]] };

  const verts: Vec3[] = [a, b, c];
  const flags = [aboveA, aboveB, aboveC];

  if (count === 2) {
    const hi: Vec3[] = [];
    const lo: Vec3[] = [];
    for (let i = 0; i < 3; i += 1) {
      if (flags[i]) hi.push(verts[i]);
      else lo.push(verts[i]);
    }
    const p1 = intersectEdge(hi[0], lo[0], thresholdY);
    const p2 = intersectEdge(hi[1], lo[0], thresholdY);
    return {
      zone: [
        [hi[0], hi[1], p1],
        [hi[1], p2, p1],
      ],
      body: [[lo[0], p1, p2]],
    };
  }

  const hi = verts[flags.findIndex((f) => f)]!;
  const lo: Vec3[] = [];
  for (let i = 0; i < 3; i += 1) {
    if (!flags[i]) lo.push(verts[i]);
  }
  const p1 = intersectEdge(hi, lo[0], thresholdY);
  const p2 = intersectEdge(hi, lo[1], thresholdY);
  return {
    zone: [[hi, p1, p2]],
    body: [
      [lo[0], lo[1], p2],
      [lo[0], p2, p1],
    ],
  };
}

function appendTriangle(positions: number[], tri: Vec3[]): void {
  for (const v of tri) {
    positions.push(v[0], v[1], v[2]);
  }
}

function edgeKeyXZ(a: Vec3, b: Vec3): string {
  const pa = `${a[0].toFixed(6)},${a[2].toFixed(6)}`;
  const pb = `${b[0].toFixed(6)},${b[2].toFixed(6)}`;
  return pa < pb ? `${pa}|${pb}` : `${pb}|${pa}`;
}

function atY(v: Vec3, y: number): Vec3 {
  return [v[0], y, v[2]];
}

/** Face de coupe plate → bandeau 1 mm (face + parois + base). */
function extrudeFlatCapToBand(capPositions: number[], zoneHeight: number): number[] {
  if (capPositions.length < 9 || zoneHeight <= 0) return capPositions;

  let topY = -Infinity;
  for (let i = 1; i < capPositions.length; i += 3) {
    topY = Math.max(topY, capPositions[i]);
  }
  const bottomY = topY - zoneHeight;
  const out: number[] = [];
  const edgeCount = new Map<string, [Vec3, Vec3]>();

  for (let i = 0; i < capPositions.length; i += 9) {
    const a: Vec3 = [capPositions[i], topY, capPositions[i + 2]];
    const b: Vec3 = [capPositions[i + 3], topY, capPositions[i + 5]];
    const c: Vec3 = [capPositions[i + 6], topY, capPositions[i + 8]];

    appendTriangle(out, [a, b, c]);

    for (const [p, q] of [
      [a, b],
      [b, c],
      [c, a],
    ] as [Vec3, Vec3][]) {
      const key = edgeKeyXZ(p, q);
      if (edgeCount.has(key)) edgeCount.delete(key);
      else edgeCount.set(key, [p, q]);
    }
  }

  for (const [a, b] of edgeCount.values()) {
    const aBot = atY(a, bottomY);
    const bBot = atY(b, bottomY);
    appendTriangle(out, [a, b, bBot]);
    appendTriangle(out, [a, bBot, aBot]);
  }

  return out;
}

function isFlatHorizontalCap(positions: number[], epsilon = 1e-5): boolean {
  if (positions.length < 9) return false;
  let minY = Infinity;
  let maxY = -Infinity;
  for (let i = 1; i < positions.length; i += 3) {
    minY = Math.min(minY, positions[i]);
    maxY = Math.max(maxY, positions[i]);
  }
  return maxY - minY < epsilon;
}

function buildTriangleSoup(positions: number[]): THREE.BufferGeometry | null {
  if (positions.length < 9) return null;

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geometry.computeVertexNormals();
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  return geometry;
}

/**
 * Bandeau vert ~1 mm — clip + extrusion de la face de coupe si le GLB n'a que le cap.
 */
export function splitCuttingZoneGeometries(
  source: THREE.BufferGeometry,
  zoneHeight = cuttingZoneHeightInModelUnits(source),
): CuttingZoneSplitResult {
  const working = source.clone();
  const geometry = working.index != null ? working.toNonIndexed() : working;

  geometry.computeBoundingBox();
  const box = geometry.boundingBox;
  if (!box || zoneHeight <= 0) {
    return { geometry: source.clone(), zone: null, hasZone: false };
  }

  const thresholdY = box.max.y - zoneHeight;
  const pos = geometry.getAttribute("position") as THREE.BufferAttribute;
  if (!pos || pos.count % 3 !== 0) {
    return { geometry: source.clone(), zone: null, hasZone: false };
  }

  const bodyPositions: number[] = [];
  const zonePositions: number[] = [];

  for (let i = 0; i < pos.count; i += 3) {
    const a: Vec3 = [pos.getX(i), pos.getY(i), pos.getZ(i)];
    const b: Vec3 = [pos.getX(i + 1), pos.getY(i + 1), pos.getZ(i + 1)];
    const c: Vec3 = [pos.getX(i + 2), pos.getY(i + 2), pos.getZ(i + 2)];

    const minY = Math.min(a[1], b[1], c[1]);
    const maxY = Math.max(a[1], b[1], c[1]);

    if (minY >= thresholdY) {
      appendTriangle(zonePositions, [a, b, c]);
    } else if (maxY < thresholdY) {
      appendTriangle(bodyPositions, [a, b, c]);
    } else {
      const { zone, body } = clipTriangleAtY(a, b, c, thresholdY);
      for (const tri of zone) appendTriangle(zonePositions, tri);
      for (const tri of body) appendTriangle(bodyPositions, tri);
    }
  }

  let zonePositionsFinal = zonePositions;
  if (isFlatHorizontalCap(zonePositions)) {
    zonePositionsFinal = extrudeFlatCapToBand(zonePositions, zoneHeight);
  }

  const bodyGeom = buildTriangleSoup(bodyPositions) ?? source.clone();
  const zone = buildTriangleSoup(zonePositionsFinal);
  bodyGeom.userData.cuttingProfileBox = box.clone();

  geometry.dispose();

  return {
    geometry: bodyGeom,
    zone,
    hasZone: zone != null,
  };
}

export function stampViewerUnitsPerMm(geometry: THREE.BufferGeometry, scale: number): void {
  geometry.userData.viewerUnitsPerMm = scale;
}
