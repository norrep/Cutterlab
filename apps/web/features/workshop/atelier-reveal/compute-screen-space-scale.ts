import * as THREE from "three";

/** Unités monde couvertes par 1 pixel à un point donné (PerspectiveCamera). */
export function worldUnitsPerScreenPixel(
  camera: THREE.Camera,
  worldPoint: THREE.Vector3,
  viewportHeight: number,
): number {
  if (!(camera instanceof THREE.PerspectiveCamera)) {
    return 1 / Math.max(1, viewportHeight);
  }

  const distance = camera.position.distanceTo(worldPoint);
  const slope = Math.tan((camera.fov * Math.PI) / 360);
  return (2 * slope * distance) / Math.max(1, viewportHeight);
}

export function screenPixelsToWorldUnits(
  pixels: number,
  camera: THREE.Camera,
  worldPoint: THREE.Vector3,
  viewportHeight: number,
): number {
  return pixels * worldUnitsPerScreenPixel(camera, worldPoint, viewportHeight);
}
