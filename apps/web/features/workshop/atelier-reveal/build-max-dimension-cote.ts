import * as THREE from "three";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import { ATELIER_REVEAL_CONFIG } from "@/features/workshop/atelier-reveal/atelier-reveal-config";
import { findCuttingEdgeMesh } from "@/features/workshop/atelier-reveal/compute-atelier-layout";
import { formatMeasureLabelMm } from "@/features/workshop/workshop-types";

export interface MaxDimensionCoteLayout {
  label: string;
  pointA: THREE.Vector3;
  pointB: THREE.Vector3;
  labelPosition: THREE.Vector3;
}

export interface OrientedBox2D {
  centerX: number;
  centerZ: number;
  axisUx: number;
  axisUz: number;
  axisVx: number;
  axisVz: number;
  minU: number;
  maxU: number;
  minV: number;
  maxV: number;
}

function measureY(footprint: THREE.Box3, unitsPerMm: number): number {
  const floatWorld =
    ATELIER_REVEAL_CONFIG.attachedMeasureFloatAboveMm * unitsPerMm;
  return footprint.max.y + floatWorld;
}

function collectFootprintPoints(
  mesh: THREE.Mesh,
  modelRoot: THREE.Object3D,
): THREE.Vector2[] {
  const rootInv = modelRoot.matrixWorld.clone().invert();
  const meshToRoot = new THREE.Matrix4().multiplyMatrices(rootInv, mesh.matrixWorld);
  const position = mesh.geometry.attributes.position;
  if (!position) return [];

  const points: THREE.Vector2[] = [];
  const vertex = new THREE.Vector3();
  const step = Math.max(1, Math.floor(position.count / 900));

  for (let i = 0; i < position.count; i += step) {
    vertex.fromBufferAttribute(position, i);
    vertex.applyMatrix4(meshToRoot);
    points.push(new THREE.Vector2(vertex.x, vertex.z));
  }

  return points;
}

function footprintCornerPoints(footprint: THREE.Box3): THREE.Vector2[] {
  const { min, max } = footprint;
  return [
    new THREE.Vector2(min.x, min.z),
    new THREE.Vector2(max.x, min.z),
    new THREE.Vector2(min.x, max.z),
    new THREE.Vector2(max.x, max.z),
  ];
}

/** Axes principaux 2D (XZ) — orientation du dessin. */
export function resolveOrientedAxes2D(points: THREE.Vector2[]): {
  axisUx: number;
  axisUz: number;
  axisVx: number;
  axisVz: number;
  centerX: number;
  centerZ: number;
} {
  if (points.length === 0) {
    return {
      axisUx: 1,
      axisUz: 0,
      axisVx: 0,
      axisVz: 1,
      centerX: 0,
      centerZ: 0,
    };
  }

  let centerX = 0;
  let centerZ = 0;
  for (const point of points) {
    centerX += point.x;
    centerZ += point.y;
  }
  centerX /= points.length;
  centerZ /= points.length;

  let cxx = 0;
  let czz = 0;
  let cxz = 0;
  for (const point of points) {
    const dx = point.x - centerX;
    const dz = point.y - centerZ;
    cxx += dx * dx;
    czz += dz * dz;
    cxz += dx * dz;
  }
  cxx /= points.length;
  czz /= points.length;
  cxz /= points.length;

  const trace = cxx + czz;
  const det = cxx * czz - cxz * cxz;
  const root = Math.sqrt(Math.max(0, (trace * trace) / 4 - det));
  const lambda1 = trace / 2 + root;

  let axisUx = cxz;
  let axisUz = lambda1 - cxx;
  if (Math.abs(axisUx) < 1e-8 && Math.abs(axisUz) < 1e-8) {
    axisUx = 1;
    axisUz = 0;
  }

  const lenU = Math.hypot(axisUx, axisUz) || 1;
  axisUx /= lenU;
  axisUz /= lenU;

  const axisVx = -axisUz;
  const axisVz = axisUx;

  return { axisUx, axisUz, axisVx, axisVz, centerX, centerZ };
}

/** OBB 2D — base d'orientation (sans rendu). */
export function computeOrientedBox2D(
  points: THREE.Vector2[],
  paddingWorld = 0,
): OrientedBox2D | null {
  if (points.length === 0) return null;

  const { axisUx, axisUz, axisVx, axisVz, centerX, centerZ } =
    resolveOrientedAxes2D(points);

  let minU = Infinity;
  let maxU = -Infinity;
  let minV = Infinity;
  let maxV = -Infinity;

  for (const point of points) {
    const dx = point.x - centerX;
    const dz = point.y - centerZ;
    const u = dx * axisUx + dz * axisUz;
    const v = dx * axisVx + dz * axisVz;
    minU = Math.min(minU, u);
    maxU = Math.max(maxU, u);
    minV = Math.min(minV, v);
    maxV = Math.max(maxV, v);
  }

  if (!Number.isFinite(minU)) return null;

  return {
    centerX,
    centerZ,
    axisUx,
    axisUz,
    axisVx,
    axisVz,
    minU: minU - paddingWorld,
    maxU: maxU + paddingWorld,
    minV: minV - paddingWorld,
    maxV: maxV + paddingWorld,
  };
}

function findExtremityPoints(
  points: THREE.Vector2[],
  box: OrientedBox2D,
  longestIsU: boolean,
  y: number,
): { pointA: THREE.Vector3; pointB: THREE.Vector3 } {
  const axisX = longestIsU ? box.axisUx : box.axisVx;
  const axisZ = longestIsU ? box.axisUz : box.axisVz;

  let minProj = Infinity;
  let maxProj = -Infinity;
  let minPoint = points[0];
  let maxPoint = points[0];

  for (const point of points) {
    const dx = point.x - box.centerX;
    const dz = point.y - box.centerZ;
    const proj = dx * axisX + dz * axisZ;
    if (proj < minProj) {
      minProj = proj;
      minPoint = point;
    }
    if (proj > maxProj) {
      maxProj = proj;
      maxPoint = point;
    }
  }

  return {
    pointA: new THREE.Vector3(minPoint.x, y, minPoint.y),
    pointB: new THREE.Vector3(maxPoint.x, y, maxPoint.y),
  };
}

export function buildMaxDimensionCote(
  modelRoot: THREE.Object3D,
  footprint: THREE.Box3,
  unitsPerMm: number,
  maxDimensionMm: number,
): MaxDimensionCoteLayout | null {
  if (maxDimensionMm <= 0 || unitsPerMm <= 0 || footprint.isEmpty()) {
    return null;
  }

  const mesh = findCuttingEdgeMesh(modelRoot);
  const sampled = mesh ? collectFootprintPoints(mesh, modelRoot) : [];
  const points =
    sampled.length >= 4 ? sampled : footprintCornerPoints(footprint);

  const box = computeOrientedBox2D(points, 0);
  if (!box) return null;

  const y = measureY(footprint, unitsPerMm);
  const spanU = box.maxU - box.minU;
  const spanV = box.maxV - box.minV;
  const longestIsU = spanU >= spanV;

  const { pointA, pointB } = findExtremityPoints(
    points,
    box,
    longestIsU,
    y,
  );

  const labelPosition = pointA.clone().lerp(pointB, 0.5);
  labelPosition.y = y + unitsPerMm * 0.55;

  return {
    label: formatMeasureLabelMm(maxDimensionMm),
    pointA,
    pointB,
    labelPosition,
  };
}

export function resolveMaxDimensionMm(
  preview: PreviewAssetView | undefined,
  fallbackMm: number,
): number {
  const manifest = preview?.workshopSize?.maxDimensionMm;
  if (typeof manifest === "number" && manifest > 0) {
    return manifest;
  }
  return fallbackMm;
}
