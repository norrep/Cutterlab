import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import sampleCutterPreview from "../../public/preview/sample-cutter.preview.json";

/** Manifest sample Atelier — étoile test (`fixtures/test-star.svg`). */
export const WORKSHOP_SAMPLE_PREVIEW = sampleCutterPreview as unknown as PreviewAssetView;

export function isPublicPreviewUrl(url: string): boolean {
  return url.startsWith("/preview/") && !url.startsWith("//");
}
