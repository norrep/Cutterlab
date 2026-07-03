import * as THREE from "three";

/** Rotation Euler pour orienter une area light (émission -Z local) vers l'origine. */
export function lookAtOriginRotation(
  position: readonly [number, number, number],
): readonly [number, number, number] {
  const anchor = new THREE.Object3D();
  anchor.position.set(position[0], position[1], position[2]);
  anchor.lookAt(0, 0, 0);
  return [anchor.rotation.x, anchor.rotation.y, anchor.rotation.z] as const;
}
