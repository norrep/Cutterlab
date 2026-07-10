import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";

export interface AtelierDimensions {
  widthMm: number;
  depthMm: number;
  heightMm: number;
  footprintLabel: string;
}

function roundMm(value: number): number {
  return Math.round(value);
}

/** Dimensions plan / empreinte depuis le manifest preview (mm moteur). */
export function resolveAtelierDimensions(
  preview?: PreviewAssetView,
): AtelierDimensions | null {
  const size = preview?.bounds?.size;
  if (!size || size.length < 3) return null;

  const [sx, sy, sz] = size;
  const { groundPlane = "xy", upAxis = "Z" } = preview?.orientation ?? {};

  let widthMm = sx;
  let depthMm = sy;
  let heightMm = sz;

  if (upAxis === "Z" && groundPlane === "xy") {
    widthMm = sx;
    depthMm = sy;
    heightMm = sz;
  }

  const w = roundMm(widthMm);
  const d = roundMm(depthMm);
  const h = roundMm(heightMm);

  return {
    widthMm: w,
    depthMm: d,
    heightMm: h,
    footprintLabel: `${w} × ${d} mm`,
  };
}
