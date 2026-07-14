import type { WorkshopManualCropBox } from "@/features/workshop/import-workshop-drawing";

export interface RasterCropState {
  sourceImageWidth: number;
  sourceImageHeight: number;
  crop: WorkshopManualCropBox;
  autoDetectedCrop?: WorkshopManualCropBox;
  confirmed: boolean;
}

export const FULL_IMAGE_CROP: WorkshopManualCropBox = {
  x: 0,
  y: 0,
  width: 1,
  height: 1,
};

export function createRasterCropState(input: {
  sourceImageWidth: number;
  sourceImageHeight: number;
  crop: WorkshopManualCropBox;
  autoDetectedCrop?: WorkshopManualCropBox;
  confirmed?: boolean;
}): RasterCropState {
  return {
    sourceImageWidth: Math.max(1, input.sourceImageWidth),
    sourceImageHeight: Math.max(1, input.sourceImageHeight),
    crop: { ...input.crop },
    autoDetectedCrop: input.autoDetectedCrop ? { ...input.autoDetectedCrop } : undefined,
    confirmed: input.confirmed ?? false,
  };
}

export function confirmRasterCrop(
  state: RasterCropState,
  crop: WorkshopManualCropBox,
): RasterCropState {
  return {
    ...state,
    crop: { ...crop },
    confirmed: true,
  };
}

/** Lit les dimensions naturelles d'un fichier image (client uniquement). */
export async function readRasterSourceDimensions(file: File): Promise<{
  width: number;
  height: number;
}> {
  if (typeof document === "undefined") {
    return { width: 1, height: 1 };
  }
  const objectUrl = URL.createObjectURL(file);
  try {
    const image = await new Promise<HTMLImageElement>((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error("IMAGE_LOAD_FAILED"));
      img.src = objectUrl;
    });
    return {
      width: Math.max(1, image.naturalWidth),
      height: Math.max(1, image.naturalHeight),
    };
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}
