"use client";

import { useMemo } from "react";
import * as THREE from "three";
import { createProductMaterial } from "@/features/product-viewer/config/material-config";

export { createProductMaterial, PRODUCT_MATERIAL } from "@/features/product-viewer/config/material-config";

/** Instance matériau produit — identité visuelle dans material-config.ts. */
export function useProductMaterial(): THREE.MeshStandardMaterial {
  return useMemo(() => createProductMaterial(), []);
}
