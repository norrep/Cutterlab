"use client";

import { useCallback, useRef, useState } from "react";
import * as THREE from "three";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import {
  PREVIEW_ROTATE_STEP_DEG,
  PREVIEW_ZOOM_FACTOR,
} from "@/features/workshop/preview/preview-config";
import { previewCameraDefaults } from "@/features/workshop/preview/preview-utils";

export function usePreviewCamera() {
  const controlsRef = useRef<OrbitControlsImpl | null>(null);
  const [modelRotationY, setModelRotationY] = useState(0);

  const rotate = useCallback(() => {
    setModelRotationY((value) => (value + PREVIEW_ROTATE_STEP_DEG) % 360);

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
    const minDistance = previewCameraDefaults.ready
      ? previewCameraDefaults.minDistance
      : 0.8;
    const nextDistance = Math.max(minDistance, offset.length() * PREVIEW_ZOOM_FACTOR);
    offset.setLength(nextDistance);
    controls.object.position.copy(controls.target).add(offset);
    controls.update();
  }, []);

  const reset = useCallback(() => {
    setModelRotationY(0);

    const controls = controlsRef.current;
    if (!controls || !previewCameraDefaults.ready) return;

    controls.target.copy(previewCameraDefaults.target);
    controls.object.position.copy(previewCameraDefaults.position);
    controls.minDistance = previewCameraDefaults.minDistance;
    controls.maxDistance = previewCameraDefaults.maxDistance;
    controls.update();
  }, []);

  return { controlsRef, modelRotationY, rotate, zoomIn, reset };
}

export type PreviewCameraControls = ReturnType<typeof usePreviewCamera>;
