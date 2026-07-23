import type { WorkshopManualCropBox } from "@/features/workshop/import-workshop-drawing";

/** Transform image fixe dans le viewport (zoom + pan explicites uniquement). */
export interface ImageTransform {
  scale: number;
  translateX: number;
  translateY: number;
}

/** Zone réelle de l'image dans un conteneur object-contain. */
export interface ObjectContainLayout {
  containerWidth: number;
  containerHeight: number;
  offsetX: number;
  offsetY: number;
  displayWidth: number;
  displayHeight: number;
}

export function computeObjectContainLayout(
  containerWidth: number,
  containerHeight: number,
  imageWidth: number,
  imageHeight: number,
): ObjectContainLayout | null {
  if (containerWidth <= 0 || containerHeight <= 0 || imageWidth <= 0 || imageHeight <= 0) {
    return null;
  }

  const scale = Math.min(containerWidth / imageWidth, containerHeight / imageHeight);
  const displayWidth = imageWidth * scale;
  const displayHeight = imageHeight * scale;

  return {
    containerWidth,
    containerHeight,
    offsetX: (containerWidth - displayWidth) / 2,
    offsetY: (containerHeight - displayHeight) / 2,
    displayWidth,
    displayHeight,
  };
}

/** Fractions 0–1 relatives aux pixels source (pas au conteneur). */
export function clampImageCrop(box: WorkshopManualCropBox): WorkshopManualCropBox {
  const width = Math.max(0.08, Math.min(1, box.width));
  const height = Math.max(0.08, Math.min(1, box.height));
  const x = Math.max(0, Math.min(1 - width, box.x));
  const y = Math.max(0, Math.min(1 - height, box.y));
  return { x, y, width, height };
}

export interface CropUsability {
  ok: boolean;
  reason?: string;
}

/** True si le recadrage est dans l'image et assez grand pour être confirmé. */
export function isCropUsable(box: WorkshopManualCropBox): CropUsability {
  if (box.width < 0.08 || box.height < 0.08) {
    return { ok: false, reason: "Le cadre est trop petit — agrandissez-le." };
  }
  if (box.x < 0 || box.y < 0 || box.x + box.width > 1.001 || box.y + box.height > 1.001) {
    return { ok: false, reason: "Le cadre dépasse l'image — repositionnez-le." };
  }
  return { ok: true };
}

export function imageCropToOverlayPixels(
  crop: WorkshopManualCropBox,
  layout: ObjectContainLayout,
): { left: number; top: number; width: number; height: number } {
  return {
    left: layout.offsetX + crop.x * layout.displayWidth,
    top: layout.offsetY + crop.y * layout.displayHeight,
    width: crop.width * layout.displayWidth,
    height: crop.height * layout.displayHeight,
  };
}

export type CropResizeMode =
  | "resize-nw"
  | "resize-ne"
  | "resize-sw"
  | "resize-se"
  | "resize-n"
  | "resize-s"
  | "resize-e"
  | "resize-w";

export function applyCropResize(
  mode: CropResizeMode,
  start: WorkshopManualCropBox,
  ndx: number,
  ndy: number,
): WorkshopManualCropBox {
  let { x, y, width, height } = start;

  if (mode.includes("e")) {
    width = start.width + ndx;
  }
  if (mode.includes("w")) {
    width = start.width - ndx;
    x = start.x + ndx;
  }
  if (mode.includes("s")) {
    height = start.height + ndy;
  }
  if (mode.includes("n")) {
    height = start.height - ndy;
    y = start.y + ndy;
  }

  return clampImageCrop({ x, y, width, height });
}

export function computeCropFitView(
  crop: WorkshopManualCropBox,
  layout: ObjectContainLayout,
  targetFraction = 0.72,
): ImageTransform {
  const cropDisplayW = crop.width * layout.displayWidth;
  const cropDisplayH = crop.height * layout.displayHeight;
  const zoomX = (layout.containerWidth * targetFraction) / Math.max(1, cropDisplayW);
  const zoomY = (layout.containerHeight * targetFraction) / Math.max(1, cropDisplayH);
  const scale = Math.min(4, Math.max(1, Math.min(zoomX, zoomY)));

  const cropCenterX = layout.offsetX + (crop.x + crop.width / 2) * layout.displayWidth;
  const cropCenterY = layout.offsetY + (crop.y + crop.height / 2) * layout.displayHeight;
  const viewCenterX = layout.containerWidth / 2;
  const viewCenterY = layout.containerHeight / 2;

  return {
    scale,
    translateX: (viewCenterX - cropCenterX) * scale,
    translateY: (viewCenterY - cropCenterY) * scale,
  };
}

export function pointerToImageCrop(
  clientX: number,
  clientY: number,
  containerRect: DOMRect,
  layout: ObjectContainLayout,
): { x: number; y: number } {
  const localX = clientX - containerRect.left - layout.offsetX;
  const localY = clientY - containerRect.top - layout.offsetY;
  return {
    x: localX / layout.displayWidth,
    y: localY / layout.displayHeight,
  };
}
