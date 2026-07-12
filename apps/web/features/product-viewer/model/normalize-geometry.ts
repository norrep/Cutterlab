import * as THREE from "three";
import { mergeVertices } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { VIEWER_MODEL } from "@/features/product-viewer/config/viewer-config";
import { stampViewerUnitsPerMm } from "@/features/product-viewer/model/cutting-zone-geometry";
import type { FunctionalBandDescriptor } from "@/features/product-viewer/types/preview-asset";

function normalizeGeometryVertices(
  geometry: THREE.BufferGeometry,
  targetMaxSize = VIEWER_MODEL.targetMaxSize,
): THREE.BufferGeometry {
  const next = geometry;
  next.computeBoundingBox();

  const box = next.boundingBox;
  if (!box) return next;

  const size = new THREE.Vector3();
  box.getSize(size);
  const maxDim = Math.max(size.x, size.y, size.z, 0.001);
  const scale = targetMaxSize / maxDim;
  next.scale(scale, scale, scale);

  next.computeBoundingBox();
  const aligned = next.boundingBox;
  if (!aligned) return next;

  const center = new THREE.Vector3();
  aligned.getCenter(center);
  next.translate(-center.x, -aligned.min.y + VIEWER_MODEL.groundOffset, -center.z);

  stampViewerUnitsPerMm(next, scale);
  next.computeVertexNormals();
  next.computeBoundingBox();
  next.computeBoundingSphere();
  return next;
}

export function normalizeGeometry(
  geometry: THREE.BufferGeometry,
  targetMaxSize = VIEWER_MODEL.targetMaxSize,
): THREE.BufferGeometry {
  const merged = mergeVertices(geometry.clone());
  return normalizeGeometryVertices(merged, targetMaxSize);
}

/** STL moteur (Z-up) → espace viewer Y-up. */
export function normalizeStlGeometry(raw: THREE.BufferGeometry): THREE.BufferGeometry {
  const merged = mergeVertices(raw.clone());
  merged.rotateX(-Math.PI / 2);
  merged.computeVertexNormals();
  return normalizeGeometryVertices(merged);
}

/**
 * GLB preview (Z-up, indexe) → espace viewer Y-up.
 * Ne pas appeler mergeVertices : parois fines / sommets dupliques.
 */
export function normalizeGlbGeometry(raw: THREE.BufferGeometry): THREE.BufferGeometry {
  const source = raw.index != null ? raw.clone().toNonIndexed() : raw.clone();
  source.deleteAttribute("normal");
  source.rotateX(-Math.PI / 2);
  source.computeVertexNormals();
  return normalizeGeometryVertices(source);
}

export function extractFirstMeshGeometry(root: THREE.Object3D): THREE.BufferGeometry {
  let geometry: THREE.BufferGeometry | null = null;
  root.traverse((child) => {
    if (geometry) return;
    if (child instanceof THREE.Mesh) {
      geometry = child.geometry.clone();
    }
  });
  if (!geometry) {
    throw new Error("Aucun mesh trouve dans le Preview Asset GLB.");
  }
  return geometry;
}

export const HERO_MOMENT_GLB_REGIONS = ["cutting_edge", "handle"] as const;
export type HeroMomentGlbRegion = (typeof HERO_MOMENT_GLB_REGIONS)[number];
export const HERO_MOMENT_RIB_PREFIX = "rib_";

export interface NormalizedGlbRegions {
  cutting_edge: THREE.BufferGeometry;
  cutting_zone?: THREE.BufferGeometry;
  handle?: THREE.BufferGeometry;
  ribs: THREE.BufferGeometry[];
  product?: THREE.BufferGeometry;
}

function isRibNodeName(name: string): boolean {
  return name.startsWith(HERO_MOMENT_RIB_PREFIX) || name === "ribs";
}

/** Extrait les géométries nommées du GLB (transform monde bakee). */
export function extractGlbRegionGeometries(root: THREE.Object3D): Partial<NormalizedGlbRegions> {
  const cutting_edge: THREE.BufferGeometry[] = [];
  const cutting_zone: THREE.BufferGeometry[] = [];
  const handle: THREE.BufferGeometry[] = [];
  const ribs: THREE.BufferGeometry[] = [];
  const product: THREE.BufferGeometry[] = [];
  root.updateWorldMatrix(true, true);

  root.traverse((child) => {
    if (!(child instanceof THREE.Mesh)) return;
    const geometry = child.geometry.clone();
    geometry.applyMatrix4(child.matrixWorld);

    if (child.name === "cutting_edge") {
      cutting_edge.push(geometry);
    } else if (child.name === "cutting_zone") {
      cutting_zone.push(geometry);
    } else if (child.name === "handle") {
      handle.push(geometry);
    } else if (child.name === "product") {
      product.push(geometry);
    } else if (isRibNodeName(child.name)) {
      ribs.push(geometry);
    }
  });

  const result: Partial<NormalizedGlbRegions> = {};
  if (cutting_edge[0]) result.cutting_edge = cutting_edge[0];
  if (cutting_zone[0]) result.cutting_zone = cutting_zone[0];
  if (handle[0]) result.handle = handle[0];
  if (ribs.length > 0) result.ribs = ribs;
  if (product[0]) result.product = product[0];
  return result;
}

function prepareGlbSourceGeometry(raw: THREE.BufferGeometry): THREE.BufferGeometry {
  const source = raw.index != null ? raw.clone().toNonIndexed() : raw.clone();
  source.deleteAttribute("normal");
  source.rotateX(-Math.PI / 2);
  return source;
}

/**
 * Normalise toutes les régions avec la même échelle et la même translation
 * (union bbox) — préserve l'alignement lame / poignée / renforts.
 */
export function normalizeGlbRegionGeometries(
  raw: Partial<NormalizedGlbRegions>,
  targetMaxSize = VIEWER_MODEL.targetMaxSize,
): NormalizedGlbRegions | null {
  if (!raw.cutting_edge) return null;

  const entries: { key: string; geometry: THREE.BufferGeometry }[] = [
    { key: "cutting_edge", geometry: prepareGlbSourceGeometry(raw.cutting_edge) },
  ];
  if (raw.cutting_zone) {
    entries.push({
      key: "cutting_zone",
      geometry: prepareGlbSourceGeometry(raw.cutting_zone),
    });
  }
  if (raw.handle) {
    entries.push({ key: "handle", geometry: prepareGlbSourceGeometry(raw.handle) });
  }
  for (let i = 0; i < (raw.ribs?.length ?? 0); i += 1) {
    entries.push({
      key: `rib_${i}`,
      geometry: prepareGlbSourceGeometry(raw.ribs![i]),
    });
  }
  if (raw.product && !raw.handle && (raw.ribs?.length ?? 0) === 0) {
    entries.push({ key: "product", geometry: prepareGlbSourceGeometry(raw.product) });
  }

  const union = new THREE.Box3();
  for (const { geometry } of entries) {
    geometry.computeBoundingBox();
    if (geometry.boundingBox) union.union(geometry.boundingBox);
  }

  const unionSize = new THREE.Vector3();
  union.getSize(unionSize);
  const maxDim = Math.max(unionSize.x, unionSize.y, unionSize.z, 0.001);
  const scale = targetMaxSize / maxDim;

  for (const { geometry } of entries) {
    geometry.scale(scale, scale, scale);
  }

  union.makeEmpty();
  for (const { geometry } of entries) {
    geometry.computeBoundingBox();
    if (geometry.boundingBox) union.union(geometry.boundingBox);
  }

  const unionCenter = new THREE.Vector3();
  union.getCenter(unionCenter);
  const translate = new THREE.Vector3(
    -unionCenter.x,
    -union.min.y + VIEWER_MODEL.groundOffset,
    -unionCenter.z,
  );

  const result: NormalizedGlbRegions = {
    cutting_edge: entries[0].geometry,
    ribs: [],
  };

  for (const entry of entries) {
    entry.geometry.translate(translate.x, translate.y, translate.z);
    stampViewerUnitsPerMm(entry.geometry, scale);
    entry.geometry.computeVertexNormals();
    entry.geometry.computeBoundingBox();
    entry.geometry.computeBoundingSphere();
  }

  if (raw.handle) {
    result.handle = entries.find((e) => e.key === "handle")!.geometry;
  }

  const zoneEntry = entries.find((e) => e.key === "cutting_zone");
  if (zoneEntry) {
    result.cutting_zone = zoneEntry.geometry;
    const profileBox = new THREE.Box3();
    result.cutting_edge.computeBoundingBox();
    zoneEntry.geometry.computeBoundingBox();
    if (result.cutting_edge.boundingBox) profileBox.union(result.cutting_edge.boundingBox);
    if (zoneEntry.geometry.boundingBox) profileBox.union(zoneEntry.geometry.boundingBox);
    result.cutting_edge.userData.cuttingProfileBox = profileBox;
  }

  const productEntry = entries.find((e) => e.key === "product");
  if (productEntry) {
    result.product = productEntry.geometry;
  }

  result.ribs = entries.filter((e) => e.key.startsWith(HERO_MOMENT_RIB_PREFIX)).map((e) => e.geometry);

  return result;
}

export function hasHeroMomentGlbRegions(
  regions: NormalizedGlbRegions | null,
): regions is NormalizedGlbRegions {
  return regions?.cutting_edge != null;
}

export interface NormalizedSingleProductMesh {
  product: THREE.BufferGeometry;
  bandTopY: number;
  bandBottomY: number;
  revealMinY: number;
  revealMaxY: number;
}

/** Normalise le mesh product unique (Phase 2 — shader reveal + bande fonctionnelle). */
export function normalizeSingleProductMesh(
  rawProduct: THREE.BufferGeometry,
  functionalBand: FunctionalBandDescriptor | undefined,
  targetMaxSize = VIEWER_MODEL.targetMaxSize,
): NormalizedSingleProductMesh {
  const geometry = prepareGlbSourceGeometry(rawProduct);
  geometry.computeBoundingBox();
  const box = geometry.boundingBox;
  if (!box) {
    throw new Error("BBox product vide après préparation GLB.");
  }

  const size = new THREE.Vector3();
  box.getSize(size);
  const maxDim = Math.max(size.x, size.y, size.z, 0.001);
  const scale = targetMaxSize / maxDim;
  geometry.scale(scale, scale, scale);

  geometry.computeBoundingBox();
  const scaledBox = geometry.boundingBox!;
  const center = new THREE.Vector3();
  scaledBox.getCenter(center);
  const translate = new THREE.Vector3(
    -center.x,
    -scaledBox.min.y + VIEWER_MODEL.groundOffset,
    -center.z,
  );
  geometry.translate(translate.x, translate.y, translate.z);
  stampViewerUnitsPerMm(geometry, scale);
  geometry.computeVertexNormals();
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();

  const revealMinY = geometry.boundingBox?.min.y ?? 0;
  const revealMaxY = geometry.boundingBox?.max.y ?? 1;

  let bandTopY = revealMaxY;
  let bandBottomY = revealMaxY - VIEWER_MODEL.cuttingZoneMm * scale;
  if (functionalBand?.enabled) {
    const topZ = functionalBand.bandTopPreviewZ ?? revealMaxY / scale;
    const bottomZ = functionalBand.bandBottomPreviewZ ?? topZ - (functionalBand.heightMm ?? 1);
    bandTopY = topZ * scale + translate.y;
    bandBottomY = bottomZ * scale + translate.y;
  }

  const profileBox = new THREE.Box3(
    new THREE.Vector3(scaledBox.min.x + translate.x, bandBottomY, scaledBox.min.z + translate.z),
    new THREE.Vector3(scaledBox.max.x + translate.x, bandTopY, scaledBox.max.z + translate.z),
  );
  geometry.userData.cuttingProfileBox = profileBox;

  return {
    product: geometry,
    bandTopY,
    bandBottomY,
    revealMinY,
    revealMaxY,
  };
}

export interface NormalizedProductionWorkshopMesh {
  product: THREE.BufferGeometry;
  /** Facteur viewer-units / mm source — cohérence grille 10 mm. */
  unitsPerMm: number;
  /**
   * Chaîne de transformation appliquée (Z-up mm → Y-up viewer) :
   * 1. toNonIndexed (si indexé — topologie préservée)
   * 2. rotateX(-π/2) : (x,y,z)_zup → (x,z,-y)_yup
   * 3. scale uniforme s = targetMaxSize / max(bbox)
   * 4. translate : centre X/Z, min Y → groundOffset
   */
  transformSteps: string[];
}

/**
 * Mesh production B3 → espace viewer Atelier (Y-up, échelle métrique conservée).
 * Ne modifie pas la topologie ; pas de mergeVertices, split, clip ni bande fonctionnelle.
 */
export function normalizeProductionMeshForWorkshop(
  rawProduct: THREE.BufferGeometry,
  targetMaxSize = VIEWER_MODEL.targetMaxSize,
): NormalizedProductionWorkshopMesh {
  const geometry = prepareGlbSourceGeometry(rawProduct);
  geometry.computeBoundingBox();
  const box = geometry.boundingBox;
  if (!box) {
    throw new Error("BBox product vide après préparation GLB production.");
  }

  const size = new THREE.Vector3();
  box.getSize(size);
  const maxDim = Math.max(size.x, size.y, size.z, 0.001);
  const scale = targetMaxSize / maxDim;
  geometry.scale(scale, scale, scale);

  geometry.computeBoundingBox();
  const scaledBox = geometry.boundingBox!;
  const center = new THREE.Vector3();
  scaledBox.getCenter(center);
  const translate = new THREE.Vector3(
    -center.x,
    -scaledBox.min.y + VIEWER_MODEL.groundOffset,
    -center.z,
  );
  geometry.translate(translate.x, translate.y, translate.z);
  stampViewerUnitsPerMm(geometry, scale);
  geometry.computeVertexNormals();
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();

  return {
    product: geometry,
    unitsPerMm: scale,
    transformSteps: [
      "toNonIndexed_if_indexed",
      "rotateX(-PI/2)",
      `uniformScale(${scale.toFixed(6)})`,
      `translate(${translate.x.toFixed(4)}, ${translate.y.toFixed(4)}, ${translate.z.toFixed(4)})`,
    ],
  };
}

export function isSingleProductGlb(
  raw: Partial<NormalizedGlbRegions>,
): boolean {
  return raw.product != null && raw.cutting_edge == null && (raw.ribs?.length ?? 0) === 0;
}
