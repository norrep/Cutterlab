"use client";

import { useCallback, useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
import { VIEWER_INTERACTION } from "@/features/product-viewer/config/viewer-config";

/** Rotation animée du modèle — le bouton Pivoter ne touche jamais la caméra. */
export function ModelRotation() {
  const { modelGroupRef, modelRotationRad, modelRotationTargetRad } = useViewerStore();

  useFrame((_, delta) => {
    const group = modelGroupRef.current;
    if (!group) return;

    modelRotationRad.current = THREE.MathUtils.lerp(
      modelRotationRad.current,
      modelRotationTargetRad.current,
      Math.min(1, delta * VIEWER_INTERACTION.rotateLerpSpeed),
    );
    group.rotation.y = modelRotationRad.current;
  });

  return null;
}
