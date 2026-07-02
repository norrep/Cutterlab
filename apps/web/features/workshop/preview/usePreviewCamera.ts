"use client";

import { useCallback, useRef } from "react";
import * as THREE from "three";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import {
  PREVIEW_CAMERA,
  PREVIEW_CONTROL_LIMITS,
  PREVIEW_ROTATE_STEP_DEG,
  PREVIEW_ZOOM_FACTOR,
} from "@/features/workshop/preview/preview-config";

export function usePreviewCamera() {
  const controlsRef = useRef<OrbitControlsImpl | null>(null);

  const rotate = useCallback(() => {
    const controls = controlsRef.current;
    if (!controls) return;

    const offset = new THREE.Vector3()
      .copy(controls.object.position)
      .sub(controls.target);
    const spherical = new THREE.Spherical().setFromVector3(offset);
    spherical.theta += THREE.MathUtils.degToRad(PREVIEW_ROTATE_STEP_DEG);
    spherical.makeSafe();

    offset.setFromSpherical(spherical);
    controls.object.position.copy(controls.target).add(offset);
    controls.update();
  }, []);

  const zoomIn = useCallback(() => {
    const controls = controlsRef.current;
    if (!controls) return;

    const offset = new THREE.Vector3()
      .copy(controls.object.position)
      .sub(controls.target);
    const nextDistance = Math.max(
      PREVIEW_CONTROL_LIMITS.minDistance,
      offset.length() * PREVIEW_ZOOM_FACTOR,
    );
    offset.setLength(nextDistance);
    controls.object.position.copy(controls.target).add(offset);
    controls.update();
  }, []);

  const reset = useCallback(() => {
    const controls = controlsRef.current;
    if (!controls) return;

    controls.target.set(...PREVIEW_CAMERA.target);
    controls.object.position.set(...PREVIEW_CAMERA.position);
    controls.update();
  }, []);

  return { controlsRef, rotate, zoomIn, reset };
}

export type PreviewCameraControls = ReturnType<typeof usePreviewCamera>;
