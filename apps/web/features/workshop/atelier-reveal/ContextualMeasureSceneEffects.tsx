"use client";

import { useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
import { CONTEXTUAL_MEASURE_CONFIG } from "@/features/workshop/contextual-measure/contextual-measure-config";

/** Boost cutter luminosity while dimension feedback is active. */
export function ContextualMeasureSceneEffects({
  intensity,
}: {
  intensity: number;
}) {
  const { modelGroupRef } = useViewerStore();
  const baselineRef = useRef(new WeakMap<THREE.Material, number>());

  useFrame(() => {
    const group = modelGroupRef.current;
    if (!group) return;

    group.traverse((object) => {
      if (!(object instanceof THREE.Mesh)) return;

      const materials = Array.isArray(object.material)
        ? object.material
        : [object.material];

      for (const material of materials) {
        if (!(material instanceof THREE.MeshStandardMaterial)) continue;

        if (!baselineRef.current.has(material)) {
          baselineRef.current.set(material, material.emissiveIntensity);
        }

        const baseline = baselineRef.current.get(material)!;
        const boost = CONTEXTUAL_MEASURE_CONFIG.cutterBrightnessBoost * intensity;
        material.emissiveIntensity = baseline * (1 + boost);
      }
    });
  });

  return null;
}
