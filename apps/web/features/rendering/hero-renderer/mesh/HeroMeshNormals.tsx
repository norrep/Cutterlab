"use client";

import { useLayoutEffect } from "react";
import { Mesh } from "three";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
import { computeCreaseNormals } from "@/features/rendering/hero-renderer/mesh/compute-crease-normals";
import {
  HERO_NORMAL_CONFIG,
  type HeroNormalConfig,
} from "@/features/rendering/hero-renderer/mesh/normal-config";

interface HeroMeshNormalsProps {
  config?: HeroNormalConfig;
  modelReady: boolean;
}

/**
 * Applique les normales crease angle sur ProductModelMesh — passe rendu Hero.
 */
export function HeroMeshNormals({
  config = HERO_NORMAL_CONFIG,
  modelReady,
}: HeroMeshNormalsProps) {
  const { modelGroupRef } = useViewerStore();

  useLayoutEffect(() => {
    if (!config.enabled || !modelReady) return;

    const group = modelGroupRef.current;
    if (!group) return;

    const meshNames = [
      "ProductModelCuttingEdge",
      "ProductModelCuttingEdgeCuttingZone",
      "ProductModelHandle",
      "ProductModelProduct",
      "ProductModelProductCuttingZone",
      "ProductModelHeroProduct",
      "ProductModelMesh",
      "ProductModelMeshCuttingZone",
    ] as const;

    for (const name of meshNames) {
      const mesh = group.getObjectByName(name) as Mesh | undefined;
      if (!mesh?.geometry) continue;
      computeCreaseNormals(mesh.geometry, config.creaseAngleDeg, config.weldPrecision);
    }

    group.traverse((child) => {
      if (!(child instanceof Mesh)) return;
      if (!child.name.startsWith("ProductModelRib_")) return;
      computeCreaseNormals(child.geometry, config.creaseAngleDeg, config.weldPrecision);
    });
  }, [config, modelGroupRef, modelReady]);

  return null;
}
