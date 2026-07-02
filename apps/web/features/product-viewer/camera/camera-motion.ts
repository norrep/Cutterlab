import * as THREE from "three";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";

function easeInOutCubic(t: number): number {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

interface MotionOptions {
  durationMs?: number;
  onComplete?: () => void;
}

/** Resynchronise OrbitControls après modification directe de la caméra. */
function syncOrbitControls(controls: OrbitControlsImpl) {
  controls.update();
}

export function animateCameraRig(
  controls: OrbitControlsImpl,
  targetPosition: THREE.Vector3,
  targetLookAt: THREE.Vector3,
  options: MotionOptions = {},
): () => void {
  const { durationMs = 680, onComplete } = options;
  const startPos = controls.object.position.clone();
  const startTarget = controls.target.clone();
  const startTime = performance.now();
  let frameId = 0;

  const tick = (now: number) => {
    const raw = Math.min(1, (now - startTime) / durationMs);
    const t = easeInOutCubic(raw);

    controls.target.lerpVectors(startTarget, targetLookAt, t);
    controls.object.position.lerpVectors(startPos, targetPosition, t);
    syncOrbitControls(controls);

    if (raw < 1) {
      frameId = requestAnimationFrame(tick);
    } else {
      controls.target.copy(targetLookAt);
      controls.object.position.copy(targetPosition);
      syncOrbitControls(controls);
      onComplete?.();
    }
  };

  frameId = requestAnimationFrame(tick);
  return () => cancelAnimationFrame(frameId);
}

export function animateCameraDistance(
  controls: OrbitControlsImpl,
  targetDistance: number,
  options: MotionOptions = {},
): () => void {
  const offset = controls.object.position.clone().sub(controls.target);
  const currentDistance = offset.length();
  if (currentDistance < 1e-8) return () => {};

  offset.normalize();
  const endPosition = controls.target.clone().addScaledVector(offset, targetDistance);

  if (Math.abs(currentDistance - targetDistance) < currentDistance * 0.02) {
    return () => {};
  }

  return animateCameraRig(controls, endPosition, controls.target.clone(), options);
}
