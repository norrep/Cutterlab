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
  const {
    motionCancelRef,
    modelRotationTargetRad: modelRotationTargetRadRef,
    modelRotationRad: modelRotationRadRef,
    controlsRef,
    homeFrameRef,
    modelGroupRef,
  } = useViewerStore();

  const cancelMotion = useCallback(() => {
    motionCancelRef.current?.();
    motionCancelRef.current = null;
  }, [motionCancelRef]);

  const rotate = useCallback(() => {
    cancelMotion();
    modelRotationTargetRadRef.current += THREE.MathUtils.degToRad(
      VIEWER_INTERACTION.rotateStepDeg,
    );
  }, [cancelMotion, modelRotationTargetRadRef]);

  const zoomIn = useCallback(() => {
    const controls = controlsRef.current;
    if (!controls) return;

    cancelMotion();
    const distance = controls.object.position.distanceTo(controls.target);
    const minDistance = homeFrameRef.current?.minDistance ?? 0.4;
    const next = Math.max(minDistance, distance * VIEWER_INTERACTION.zoomFactor);

    motionCancelRef.current = animateCameraDistance(controls, next, {
      durationMs: VIEWER_INTERACTION.zoomDurationMs,
    });
  }, [cancelMotion, controlsRef, homeFrameRef, motionCancelRef]);

  const reset = useCallback(() => {
    const controls = controlsRef.current;
    const home = homeFrameRef.current;
    if (!controls || !home) return;

    cancelMotion();
    modelRotationTargetRadRef.current = 0;
    modelRotationRadRef.current = 0;
    if (modelGroupRef.current) {
      modelGroupRef.current.rotation.y = 0;
    }

    motionCancelRef.current = animateCameraRig(
      controls,
      home.position.clone(),
      home.target.clone(),
      { durationMs: VIEWER_INTERACTION.resetDurationMs },
    );
  }, [
    cancelMotion,
    controlsRef,
    homeFrameRef,
    modelGroupRef,
    modelRotationRadRef,
    modelRotationTargetRadRef,
    motionCancelRef,
  ]);

  return { rotate, zoomIn, reset };
}
