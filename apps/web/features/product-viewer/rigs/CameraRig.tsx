"use client";

import { useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import {
  applyCameraHomeFrame,
  computeCameraHomeFrame,
} from "@/features/product-viewer/camera/frame-camera";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";

import type { CameraHints } from "@/features/product-viewer/types/preview-asset";

interface CameraRigProps {
  modelVersion: number;
  cameraHints?: CameraHints;
  onFramed: () => void;
}

/** Cadrage unique après chargement — jamais recalculé au resize ni au render. */
export function CameraRig({ modelVersion, cameraHints, onFramed }: CameraRigProps) {
  const camera = useThree((state) => state.camera);
  const controls = useThree((state) => state.controls as OrbitControlsImpl | undefined);
  const { width, height } = useThree((state) => state.size);
  const { modelGroupRef, homeFrameRef, framedRef } = useViewerStore();
  const lastVersionRef = useRef(-1);
  const notifiedRef = useRef(false);

  useFrame(() => {
    if (modelVersion <= 0 || lastVersionRef.current === modelVersion) return;
    if (width <= 0 || height <= 0) return;

    const group = modelGroupRef.current;
    if (!group || !(camera instanceof THREE.PerspectiveCamera) || !controls) return;

    group.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(group);
    if (box.isEmpty()) return;

    const frame = computeCameraHomeFrame(camera, box, width / height, cameraHints);
    homeFrameRef.current = frame;
    applyCameraHomeFrame(camera, frame, controls);

    lastVersionRef.current = modelVersion;
    framedRef.current = true;

    if (!notifiedRef.current) {
      notifiedRef.current = true;
      onFramed();
    }
  });

  return null;
}
