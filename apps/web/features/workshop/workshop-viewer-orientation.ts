import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";

export interface WorkshopViewerOrientation {
  rotateY180: boolean;
  rotateZ180: boolean;
}

/** Orientation Atelier — lame vers l'utilisateur, dessin aligné avec le contour 2D. */
export function resolveWorkshopViewerOrientation(
  workshopPreview?: PreviewAssetView["workshopPreview"],
): WorkshopViewerOrientation {
  const wp = workshopPreview;
  if (!wp) {
    return { rotateY180: true, rotateZ180: false };
  }
  return {
    rotateY180: wp.rotateY180 ?? true,
    rotateZ180: wp.rotateZ180 ?? false,
  };
}

export function workshopOrientationEuler(
  orientation: WorkshopViewerOrientation,
): [number, number, number] {
  return [
    0,
    orientation.rotateY180 ? Math.PI : 0,
    orientation.rotateZ180 ? Math.PI : 0,
  ];
}
