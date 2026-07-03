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

function appendTriangle(positions: number[], a: Vec3, b: Vec3, c: Vec3): void {
  positions.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]);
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
 * Bandeau vert = triangles entièrement dans le dernier mm (pas de clip au plan).
 * Préserve les parois fines — évite les trous des triangles clippés.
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
      appendTriangle(zonePositions, a, b, c);
    } else if (maxY < thresholdY) {
      appendTriangle(bodyPositions, a, b, c);
    } else {
      // Triangle à cheval : corps (parois continues), pas de clip.
      appendTriangle(bodyPositions, a, b, c);
    }
  }

  const bodyGeom = buildTriangleSoup(bodyPositions) ?? source.clone();
  const zone = buildTriangleSoup(zonePositions);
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
