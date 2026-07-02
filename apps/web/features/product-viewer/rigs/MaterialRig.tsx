"use client";

import { useMemo } from "react";
import * as THREE from "three";
import { createProductMaterial } from "@/features/product-viewer/config/material-config";
import { useRenderPreset } from "@/features/product-viewer/state/render-preset-context";

export { createProductMaterial, PRODUCT_MATERIAL } from "@/features/product-viewer/config/material-config";

/** Matériau PLA hero — preset centralisé. */
export function useProductMaterial(): THREE.MeshStandardMaterial {
  const { material } = useRenderPreset();
  return useMemo(() => createProductMaterial(material), [material]);
}
