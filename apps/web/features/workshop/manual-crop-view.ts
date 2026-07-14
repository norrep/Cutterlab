import type { WorkshopManualCropBox } from "@/features/workshop/import-workshop-drawing";
import {
  computeCropFitView,
  computeObjectContainLayout,
  type ImageTransform,
  type ObjectContainLayout,
} from "@/features/workshop/manual-crop-layout";

/** Transform image fixe — indépendant du crop source. */
export const DEFAULT_IMAGE_TRANSFORM: ImageTransform = {
  scale: 1,
  translateX: 0,
  translateY: 0,
};

/** Fit initial à l'ouverture uniquement — jamais pendant l'édition du crop. */
export function resolveInitialCropEditorTransform(
  layout: ObjectContainLayout,
  initialCrop: WorkshopManualCropBox,
  variant: "inline" | "step",
): ImageTransform {
  if (variant === "inline") return { ...DEFAULT_IMAGE_TRANSFORM };
  return computeCropFitView(initialCrop, layout);
}

export function imageTransformEquals(a: ImageTransform, b: ImageTransform): boolean {
  return a.scale === b.scale && a.translateX === b.translateX && a.translateY === b.translateY;
}

export function applyWheelZoom(
  transform: ImageTransform,
  deltaY: number,
  step = 0.12,
  min = 1,
  max = 4,
): ImageTransform {
  const delta = deltaY > 0 ? -step : step;
  return {
    ...transform,
    scale: Math.min(max, Math.max(min, transform.scale + delta)),
  };
}

export function computeContainLayoutForImage(
  containerWidth: number,
  containerHeight: number,
  imageWidth: number,
  imageHeight: number,
): ObjectContainLayout | null {
  return computeObjectContainLayout(containerWidth, containerHeight, imageWidth, imageHeight);
}
