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

export function isSingleProductShaderPipeline(
  preview: PreviewAssetView | null | undefined,
): boolean {
  return (
    preview?.previewGeometry?.regionStrategy === "shader" ||
    preview?.previewGeometry?.pipelineVersion === "single_product_mesh_v2"
  );
}
