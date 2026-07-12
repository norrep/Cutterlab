"use client";

import { createContext, useContext, type ReactNode } from "react";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";

const PreviewAssetContext = createContext<PreviewAssetView | null>(null);

export function PreviewAssetProvider({
  preview,
  children,
}: {
  preview?: PreviewAssetView;
  children: ReactNode;
}) {
  return (
    <PreviewAssetContext.Provider value={preview ?? null}>
      {children}
    </PreviewAssetContext.Provider>
  );
}

export function usePreviewAsset(): PreviewAssetView | null {
  return useContext(PreviewAssetContext);
}

export function isProductionMeshStaticPipeline(
  preview: PreviewAssetView | null | undefined,
): boolean {
  const version = preview?.previewGeometry?.pipelineVersion;
  return (
    version === "production_mesh_static_v1" ||
    version === "production_preview_baseline_v1" ||
    preview?.workshopPreview?.productionMeshStatic === true
  );
}

export function isSingleProductShaderPipeline(
  preview: PreviewAssetView | null | undefined,
): boolean {
  if (isProductionMeshStaticPipeline(preview)) {
    return false;
  }
  if (preview?.workshopPreview?.devSingleProductRenderMode === "standard_material") {
    return false;
  }
  return (
    preview?.previewGeometry?.regionStrategy === "shader" ||
    preview?.previewGeometry?.pipelineVersion === "single_product_mesh_v2"
  );
}

export type DevSingleProductRenderMode =
  NonNullable<PreviewAssetView["workshopPreview"]>["devSingleProductRenderMode"];

export function resolveDevSingleProductRenderMode(
  preview: PreviewAssetView | null | undefined,
): DevSingleProductRenderMode | null {
  return preview?.workshopPreview?.devSingleProductRenderMode ?? null;
}
