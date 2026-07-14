import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { DEFAULT_WORKSHOP_CLEANING } from "@/features/workshop/import-workshop-drawing";

export function rasterSourcePreviewUrl(sessionId: string, fileName: string): string {
  const suffix = path.extname(fileName).toLowerCase() || ".png";
  return `/preview/sessions/${sessionId}/source/original${suffix}`;
}

export function isRasterImportExtension(extension: string): boolean {
  return [".png", ".jpg", ".jpeg", ".webp"].includes(extension.toLowerCase());
}

/** Persiste la session raster sans lancer contour / mesh / GLB. */
export async function persistRasterImportSession(options: {
  outputDir: string;
  fileName: string;
  fileBytes: Buffer;
}): Promise<{ sourcePreviewUrl: string }> {
  const { outputDir, fileName, fileBytes } = options;
  const sourceDir = path.join(outputDir, "source");
  await mkdir(sourceDir, { recursive: true });

  const suffix = path.extname(fileName).toLowerCase() || ".png";
  await writeFile(path.join(sourceDir, `original${suffix}`), fileBytes);

  const cleaning = {
    denoise: DEFAULT_WORKSHOP_CLEANING.denoise,
    smooth: DEFAULT_WORKSHOP_CLEANING.smooth,
    invert: DEFAULT_WORKSHOP_CLEANING.invert,
    auto_crop: DEFAULT_WORKSHOP_CLEANING.autoCrop,
    use_manual_crop: DEFAULT_WORKSHOP_CLEANING.useManualCrop,
    manual_crop: DEFAULT_WORKSHOP_CLEANING.manualCrop,
    contour_fidelity: DEFAULT_WORKSHOP_CLEANING.contourFidelity,
  };

  await writeFile(
    path.join(outputDir, "session.json"),
    `${JSON.stringify(
      {
        fileName,
        sourceType: "image",
        cleaning,
      },
      null,
      2,
    )}\n`,
    "utf-8",
  );

  const sessionId = path.basename(outputDir);
  return { sourcePreviewUrl: rasterSourcePreviewUrl(sessionId, fileName) };
}
