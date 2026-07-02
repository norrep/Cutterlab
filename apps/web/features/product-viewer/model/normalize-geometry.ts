import * as THREE from "three";
import { mergeVertices } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { VIEWER_MODEL } from "@/features/product-viewer/config/viewer-config";

export function normalizeGeometry(
  geometry: THREE.BufferGeometry,
  targetMaxSize = VIEWER_MODEL.targetMaxSize,
): THREE.BufferGeometry {
  const next = geometry.clone();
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

  const merged = mergeVertices(next);
  merged.computeVertexNormals();
  merged.computeBoundingBox();
  merged.computeBoundingSphere();
  return merged;
}

export function normalizeStlGeometry(raw: THREE.BufferGeometry): THREE.BufferGeometry {
  const merged = mergeVertices(raw.clone());
  merged.rotateX(-Math.PI / 2);
  merged.computeVertexNormals();
  return normalizeGeometry(merged);
}
