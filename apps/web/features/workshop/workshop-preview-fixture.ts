import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import sampleCutterPreview from "../../public/preview/sample-cutter.preview.json";

/** Manifest sample Atelier — étoile test (`fixtures/test-star.svg`). */
export const WORKSHOP_SAMPLE_PREVIEW = sampleCutterPreview as unknown as PreviewAssetView;

export function isPublicPreviewUrl(url: string): boolean {
  return (
    (url.startsWith("/preview/") || url.startsWith("/fixtures/")) &&
    !url.startsWith("//")
  );
}

/** Cache-bust après regénération nettoyage / import. */
export function withPreviewCacheBust(url: string, revision: number): string {
  if (!url || revision <= 0) return url;
  const separator = url.includes("?") ? "&" : "?";
  return `${url}${separator}v=${revision}`;
}
