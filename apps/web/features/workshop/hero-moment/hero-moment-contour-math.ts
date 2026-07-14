import * as THREE from "three";
import { HERO_MOMENT_CONTOUR_POINTS } from "@/features/workshop/hero-moment/hero-moment-config";

export interface ContourProfile {
  /** Points XZ dans l'espace local du groupe extrude (sol = minY). */
  xzRing: THREE.Vector3[];
  minY: number;
  height: number;
}

/** Parse "x,y x,y …" → points SVG normalisés 0–1 (viewBox = width × height). */
export function parseContourSvgPoints(
  raw: string,
  viewBoxWidth = 200,
  viewBoxHeight = 200,
): THREE.Vector2[] {
  const w = Math.max(viewBoxWidth, 1);
  const h = Math.max(viewBoxHeight, 1);
  return raw.split(/\s+/).map((pair) => {
    const [x, y] = pair.split(",").map(Number);
    return new THREE.Vector2(x / w, y / h);
  });
}

function svgPointBounds(svgPoints: THREE.Vector2[]) {
  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;

  for (const p of svgPoints) {
    minX = Math.min(minX, p.x);
    maxX = Math.max(maxX, p.x);
    minY = Math.min(minY, p.y);
    maxY = Math.max(maxY, p.y);
  }

  return { minX, maxX, minY, maxY };
}

/**
 * Contour SVG propre (sommets du polygone) calé sur l'empreinte XZ du mesh.
 * La bbox SVG est mappée sur la bbox mesh — pas de rééchantillonnage triangulation.
 */
export function mapSvgContourToMeshXZ(
  svgPoints: THREE.Vector2[],
  box: THREE.Box3,
): THREE.Vector3[] {
  const { minX, maxX, minY, maxY } = svgPointBounds(svgPoints);
  const spanX = Math.max(maxX - minX, 1e-6);
  const spanY = Math.max(maxY - minY, 1e-6);
  const sizeX = box.max.x - box.min.x;
  const sizeZ = box.max.z - box.min.z;

  return svgPoints.map((p) => {
    const t = (p.x - minX) / spanX;
    const u = (p.y - minY) / spanY;
    return new THREE.Vector3(
      box.min.x + t * sizeX,
      0,
      box.max.z - u * sizeZ,
    );
  });
}

/** Courbe fermée à arêtes vives — segments droits entre sommets. */
export function buildSharpClosedCurve(
  xzRing: THREE.Vector3[],
): THREE.CurvePath<THREE.Vector3> {
  const path = new THREE.CurvePath<THREE.Vector3>();
  if (xzRing.length < 2) return path;

  for (let i = 0; i < xzRing.length; i += 1) {
    const a = xzRing[i];
    const b = xzRing[(i + 1) % xzRing.length];
    path.add(new THREE.LineCurve3(a.clone(), b.clone()));
  }

  return path;
}

/** Profil — polygone SVG aligné sur la lame, hauteur depuis le mesh. */
export function buildContourProfile(
  mesh: THREE.Mesh,
  contourPointsRaw?: string | null,
  viewBox?: { width?: number; height?: number },
): ContourProfile {
  const geometry = mesh.geometry;
  geometry.computeBoundingBox();
  const profileBox =
    (geometry.userData.cuttingProfileBox as THREE.Box3 | undefined) ?? geometry.boundingBox;
  if (!profileBox) {
    return { xzRing: [], minY: 0, height: 1 };
  }

  const pointsSource =
    contourPointsRaw?.trim() || HERO_MOMENT_CONTOUR_POINTS;
  const vbW = viewBox?.width ?? inferViewBoxWidth(pointsSource);
  const vbH = viewBox?.height ?? inferViewBoxHeight(pointsSource);
  const svgPoints = parseContourSvgPoints(pointsSource, vbW, vbH);
  const xzRing = mapSvgContourToMeshXZ(svgPoints, profileBox);

  return {
    xzRing,
    minY: profileBox.min.y,
    height: Math.max(profileBox.max.y - profileBox.min.y, 0.001),
  };
}

function inferViewBoxWidth(pointsRaw: string): number {
  let maxCoord = 0;
  for (const pair of pointsRaw.split(/\s+/)) {
    const [x] = pair.split(",").map(Number);
    if (Number.isFinite(x)) maxCoord = Math.max(maxCoord, x);
  }
  return Math.max(maxCoord, 200);
}

function inferViewBoxHeight(pointsRaw: string): number {
  let maxCoord = 0;
  for (const pair of pointsRaw.split(/\s+/)) {
    const [, y] = pair.split(",").map(Number);
    if (Number.isFinite(y)) maxCoord = Math.max(maxCoord, y);
  }
  return Math.max(maxCoord, 200);
}

/** Boucle fermée — inclut le segment retour au premier point. */
export function closedContourPoints(
  xzRing: THREE.Vector3[],
  y: number,
): THREE.Vector3[] {
  return xzRing.map((p) => new THREE.Vector3(p.x, y, p.z));
}

/** Hauteur de la lame = sommet de l'extrusion courante. */
export function cuttingEdgeY(profile: ContourProfile, extrudeT: number): number {
  return profile.minY + profile.height * Math.min(1, Math.max(0, extrudeT));
}

/** Compense scale.y depuis y=0 pour garder la base au sol. */
export function extrudeGroupOffsetY(minY: number, extrudeT: number): number {
  return minY * (1 - Math.max(0.002, extrudeT));
}
