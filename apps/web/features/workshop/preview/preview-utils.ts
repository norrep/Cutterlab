import * as THREE from "three";
import { mergeVertices } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import {
  PREVIEW_CAMERA_FIT_MARGIN,
  PREVIEW_FILL_RATIO,
  PREVIEW_MODEL_TARGET_SIZE,
} from "@/features/workshop/preview/preview-config";

export interface PreviewCameraDefaults {
  position: THREE.Vector3;
  target: THREE.Vector3;
  minDistance: number;
  maxDistance: number;
  ready: boolean;
}

export const previewCameraDefaults: PreviewCameraDefaults = {
  position: new THREE.Vector3(1.35, 0.95, 1.35),
  target: new THREE.Vector3(0, 0.06, 0),
  minDistance: 1.1,
  maxDistance: 3.8,
  ready: false,
};

/** Centre XZ, pose le modèle sur Y=0, normalise la taille, fusionne sommets dupliqués. */
export function prepareProductGeometry(
  geometry: THREE.BufferGeometry,
  targetMaxSize = PREVIEW_MODEL_TARGET_SIZE,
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
  next.translate(-center.x, -aligned.min.y + 0.003, -center.z);

  const merged = mergeVertices(next);
  merged.computeVertexNormals();
  merged.computeBoundingBox();
  merged.computeBoundingSphere();

  return merged;
}

/**
 * Prépare un STL issu du moteur Python (trimesh, axe Z vertical).
 * Rotation -90° X : Z-up → Y-up Three.js, pose sur le plan Y=0.
 */
export function prepareStlGeometry(
  geometry: THREE.BufferGeometry,
  targetMaxSize = PREVIEW_MODEL_TARGET_SIZE,
): THREE.BufferGeometry {
  const merged = mergeVertices(geometry.clone());
  merged.rotateX(-Math.PI / 2);
  merged.computeVertexNormals();
  return prepareProductGeometry(merged, targetMaxSize);
}

export function fitPreviewCamera(
  camera: THREE.PerspectiveCamera,
  controls: OrbitControlsImpl,
  object: THREE.Object3D,
  fill = PREVIEW_FILL_RATIO,
) {
  const box = new THREE.Box3().setFromObject(object);
  if (box.isEmpty()) return;

  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  const maxDim = Math.max(size.x, size.y, size.z, 0.001);

  const fovRad = THREE.MathUtils.degToRad(camera.fov);
  const fitHeight = maxDim / (2 * Math.tan(fovRad / 2) * fill);
  const fitWidth = maxDim / (2 * Math.tan(fovRad / 2) * camera.aspect * fill);
  const distance = Math.max(fitHeight, fitWidth) * PREVIEW_CAMERA_FIT_MARGIN;

  const azimuth = THREE.MathUtils.degToRad(38);
  const elevation = THREE.MathUtils.degToRad(26);

  const offset = new THREE.Vector3(
    Math.cos(elevation) * Math.sin(azimuth),
    Math.sin(elevation),
    Math.cos(elevation) * Math.cos(azimuth),
  ).multiplyScalar(distance);

  camera.position.copy(center).add(offset);
  camera.near = Math.max(0.05, distance / 150);
  camera.far = distance * 150;
  camera.updateProjectionMatrix();

  controls.target.copy(center);
  controls.minDistance = distance * 0.58;
  controls.maxDistance = distance * 2.35;
  controls.update();

  previewCameraDefaults.position.copy(camera.position);
  previewCameraDefaults.target.copy(center);
  previewCameraDefaults.minDistance = controls.minDistance;
  previewCameraDefaults.maxDistance = controls.maxDistance;
  previewCameraDefaults.ready = true;
}

export function previewDebugLog(...args: unknown[]) {
  if (process.env.NODE_ENV === "development") {
    console.debug("[preview]", ...args);
  }
}

export function previewErrorLog(...args: unknown[]) {
  if (process.env.NODE_ENV === "development") {
    console.error("[preview]", ...args);
  }
}

export function auditGeometry(geometry: THREE.BufferGeometry, label: string) {
  if (process.env.NODE_ENV !== "development") return;

  geometry.computeBoundingBox();
  const box = geometry.boundingBox;
  const position = geometry.getAttribute("position");
  if (!box || !position) {
    previewDebugLog("audit FAIL", label, "missing bbox or positions");
    return;
  }

  const size = box.getSize(new THREE.Vector3());
  previewDebugLog("audit OK", label, {
    vertices: position.count,
    size: { x: +size.x.toFixed(3), y: +size.y.toFixed(3), z: +size.z.toFixed(3) },
  });
}
