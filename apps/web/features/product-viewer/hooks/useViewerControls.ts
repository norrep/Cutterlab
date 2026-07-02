"use client";

import { useCallback } from "react";
import * as THREE from "three";
import {
  animateCameraDistance,
  animateCameraRig,
} from "@/features/product-viewer/camera/camera-motion";
import { VIEWER_INTERACTION } from "@/features/product-viewer/config/viewer-config";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";

export function useViewerControls() {
  const store = useViewerStore();

  const cancelMotion = useCallback(() => {
    store.motionCancelRef.current?.();
    store.motionCancelRef.current = null;
  }, [store]);

  const rotate = useCallback(() => {
    cancelMotion();
    store.modelRotationTargetRad.current += THREE.MathUtils.degToRad(
      VIEWER_INTERACTION.rotateStepDeg,
    );
  }, [cancelMotion, store]);

  const zoomIn = useCallback(() => {
    const controls = store.controlsRef.current;
    if (!controls) return;

    cancelMotion();
    const distance = controls.object.position.distanceTo(controls.target);
    const minDistance = store.homeFrameRef.current?.minDistance ?? 0.4;
    const next = Math.max(minDistance, distance * VIEWER_INTERACTION.zoomFactor);

    store.motionCancelRef.current = animateCameraDistance(controls, next, {
      durationMs: VIEWER_INTERACTION.zoomDurationMs,
    });
  }, [cancelMotion, store]);

  const reset = useCallback(() => {
    const controls = store.controlsRef.current;
    const home = store.homeFrameRef.current;
    if (!controls || !home) return;

    cancelMotion();
    store.modelRotationTargetRad.current = 0;
    store.modelRotationRad.current = 0;
    if (store.modelGroupRef.current) {
      store.modelGroupRef.current.rotation.y = 0;
    }

    store.motionCancelRef.current = animateCameraRig(
      controls,
      home.position.clone(),
      home.target.clone(),
      { durationMs: VIEWER_INTERACTION.resetDurationMs },
    );
  }, [cancelMotion, store]);

  return { rotate, zoomIn, reset };
}
