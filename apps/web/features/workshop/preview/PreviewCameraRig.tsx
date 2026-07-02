"use client";

import { useLayoutEffect, type RefObject } from "react";
import { useThree } from "@react-three/fiber";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import { fitPreviewCamera, previewDebugLog } from "@/features/workshop/preview/preview-utils";

interface PreviewCameraRigProps {
  controlsRef: RefObject<OrbitControlsImpl | null>;
  contentRef: RefObject<THREE.Group | null>;
  fitVersion: number;
}

export function PreviewCameraRig({
  controlsRef,
  contentRef,
  fitVersion,
}: PreviewCameraRigProps) {
  const camera = useThree((state) => state.camera);

  useLayoutEffect(() => {
    const controls = controlsRef.current;
    const content = contentRef.current;
    if (!controls || !content || !(camera instanceof THREE.PerspectiveCamera)) return;

    fitPreviewCamera(camera, controls, content);
    previewDebugLog("camera fitted", {
      position: camera.position.toArray(),
      target: controls.target.toArray(),
    });
  }, [camera, controlsRef, contentRef, fitVersion]);

  return null;
}
