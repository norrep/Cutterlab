import * as THREE from "three";
import {
  VIEWER_CAMERA,
  VIEWER_COMPOSITION,
} from "@/features/product-viewer/config/viewer-config";
import {
  resolveCameraHints,
} from "@/features/product-viewer/model/preview-asset-utils";
import type { CameraHints } from "@/features/product-viewer/types/preview-asset";

const FIT_TOLERANCE = 0.018;

export interface CameraHomeFrame {
  position: THREE.Vector3;
  target: THREE.Vector3;
  fov: number;
  minDistance: number;
  maxDistance: number;
}

interface ProjectedBounds {
  minX: number;
  maxX: number;
  minY: number;
  maxY: number;
  width: number;
  height: number;
  centerX: number;
  centerY: number;
}

function sphericalPosition(
  target: THREE.Vector3,
  distance: number,
  azimuth: number,
  elevation: number,
): THREE.Vector3 {
  const offset = new THREE.Vector3(
    Math.cos(elevation) * Math.sin(azimuth),
    Math.sin(elevation),
    Math.cos(elevation) * Math.cos(azimuth),
  ).multiplyScalar(distance);
  return target.clone().add(offset);
}

function applyPose(
  camera: THREE.PerspectiveCamera,
  position: THREE.Vector3,
  target: THREE.Vector3,
  fov: number,
) {
  camera.fov = fov;
  camera.position.copy(position);
  camera.updateProjectionMatrix();
  camera.lookAt(target);
}

function projectBounds(
  camera: THREE.PerspectiveCamera,
  box: THREE.Box3,
): ProjectedBounds {
  const corners = [
    new THREE.Vector3(box.min.x, box.min.y, box.min.z),
    new THREE.Vector3(box.min.x, box.min.y, box.max.z),
    new THREE.Vector3(box.min.x, box.max.y, box.min.z),
    new THREE.Vector3(box.min.x, box.max.y, box.max.z),
    new THREE.Vector3(box.max.x, box.min.y, box.min.z),
    new THREE.Vector3(box.max.x, box.min.y, box.max.z),
    new THREE.Vector3(box.max.x, box.max.y, box.min.z),
    new THREE.Vector3(box.max.x, box.max.y, box.max.z),
  ];

  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;

  for (const corner of corners) {
    const ndc = corner.clone().project(camera);
    minX = Math.min(minX, ndc.x);
    maxX = Math.max(maxX, ndc.x);
    minY = Math.min(minY, ndc.y);
    maxY = Math.max(maxY, ndc.y);
  }

  return {
    minX,
    maxX,
    minY,
    maxY,
    width: maxX - minX,
    height: maxY - minY,
    centerX: (minX + maxX) / 2,
    centerY: (minY + maxY) / 2,
  };
}

/** Hauteur normalisée du point d'intérêt selon l'ancrage sémantique. */
function resolveAnchorHeightRatio(targetAnchor: string): number {
  switch (targetAnchor) {
    case "cutting_edge":
      return 0.9;
    case "imprint_face":
      return 0.58;
    case "base":
      return 0.12;
    case "volume":
      return 0.48;
    case "silhouette":
      return 0.88;
    default:
      return 0.42;
  }
}

function anchorPoint(box: THREE.Box3, heightRatio: number): THREE.Vector3 {
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  return new THREE.Vector3(center.x, box.min.y + size.y * heightRatio, center.z);
}

/** Calcule le cadrage produit — appel unique après chargement du modèle. */
export function computeCameraHomeFrame(
  camera: THREE.PerspectiveCamera,
  box: THREE.Box3,
  aspect: number,
  cameraHints?: CameraHints,
): CameraHomeFrame {
  const hints = resolveCameraHints(cameraHints);
  const targetWidthNdc = hints.widthFill * 2;
  const targetHeightNdc = hints.heightFill * 2;
  if (aspect > 0) {
    camera.aspect = aspect;
    camera.updateProjectionMatrix();
  }

  const anchorRatio = resolveAnchorHeightRatio(hints.targetAnchor);
  const opticalRatio =
    hints.targetAnchor === "cutting_edge" ? hints.silhouetteRatio : anchorRatio;
  const focal = anchorPoint(box, anchorRatio);
  const optical = anchorPoint(box, opticalRatio);

  const target = focal.clone();

  const size = box.getSize(new THREE.Vector3());
  const azimuth = THREE.MathUtils.degToRad(hints.azimuthDeg);
  const elevation = THREE.MathUtils.degToRad(hints.elevationDeg);
  const fov = hints.fov;
  const tanHalf = Math.tan(THREE.MathUtils.degToRad(fov) / 2);
  const footprint = Math.max(size.x, size.z);

  let distance =
    (footprint / 2 / (tanHalf * hints.widthFill)) * hints.distanceMargin;

  const maxPasses = VIEWER_COMPOSITION.refinePasses + 4;

  for (let pass = 0; pass < maxPasses; pass += 1) {
    const position = sphericalPosition(target, distance, azimuth, elevation);
    applyPose(camera, position, target, fov);
    const bounds = projectBounds(camera, box);

    const scaleW = bounds.width / targetWidthNdc;
    const scaleH = bounds.height / targetHeightNdc;

    if (scaleW > 1 + FIT_TOLERANCE || scaleH > 1 + FIT_TOLERANCE) {
      distance *= Math.max(scaleW, scaleH) * 1.015;
      continue;
    }
    if (scaleW < 1 - FIT_TOLERANCE) {
      distance *= Math.max(0.75, scaleW * 0.982);
      continue;
    }
    break;
  }

  for (let pass = 0; pass < 5; pass += 1) {
    const position = sphericalPosition(target, distance, azimuth, elevation);
    applyPose(camera, position, target, fov);
    const bounds = projectBounds(camera, box);

    target.x -= bounds.centerX * distance * hints.centerPullX;
    target.y -= bounds.centerY * distance * hints.centerPullY;

    const opticalNdc = optical.clone().project(camera);
    target.x -= (hints.opticalCenterNdcX - opticalNdc.x) * distance * 0.42;
    target.y -= (hints.opticalCenterNdcY - opticalNdc.y) * distance * 0.42;

    if (!hints.allowClip) {
      const recheck = projectBounds(camera, box);
      if (
        recheck.maxY > 0.99 ||
        recheck.minY < -0.99 ||
        recheck.maxX > 0.99 ||
        recheck.minX < -0.99
      ) {
        distance *= 1.025;
      }
    }
  }

  const position = sphericalPosition(target, distance, azimuth, elevation);
  const homeDistance = position.distanceTo(target);

  return {
    position,
    target: target.clone(),
    fov,
    minDistance: homeDistance * 0.32,
    maxDistance: homeDistance * 3.8,
  };
}

export function applyCameraHomeFrame(
  camera: THREE.PerspectiveCamera,
  frame: CameraHomeFrame,
  controls?: { target: THREE.Vector3; minDistance: number; maxDistance: number; update: () => void },
) {
  camera.fov = frame.fov;
  camera.position.copy(frame.position);
  camera.near = Math.max(0.04, frame.position.distanceTo(frame.target) / 120);
  camera.far = frame.position.distanceTo(frame.target) * 120;
  camera.updateProjectionMatrix();
  camera.lookAt(frame.target);

  if (controls) {
    controls.target.copy(frame.target);
    controls.minDistance = frame.minDistance;
    controls.maxDistance = frame.maxDistance;
    controls.update();
  }
}
