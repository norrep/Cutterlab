"use client";

import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
import { VIEWER_INTERACTION } from "@/features/product-viewer/config/viewer-config";

/** Rotation animée du modèle — le bouton Pivoter ne touche jamais la caméra. */
export function ModelRotation() {
  const {
    modelGroupRef,
    modelRotationRad: modelRotationRadRef,
    modelRotationTargetRad: modelRotationTargetRadRef,
  } = useViewerStore();

  useFrame((_, delta) => {
    const group = modelGroupRef.current;
    if (!group) return;

    modelRotationRadRef.current = THREE.MathUtils.lerp(
      modelRotationRadRef.current,
      modelRotationTargetRadRef.current,
      Math.min(1, delta * VIEWER_INTERACTION.rotateLerpSpeed),
    );
    group.rotation.y = modelRotationRadRef.current;
  });

  return null;
}
