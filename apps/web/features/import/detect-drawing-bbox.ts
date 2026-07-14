import type { WorkshopManualCropBox } from "@/features/workshop/import-workshop-drawing";
import { clampImageCrop } from "@/features/workshop/manual-crop-layout";

/** Seuil UX centralisé — faux positif auto > cropper inutile. */
export const AUTO_CROP_CONFIDENCE_THRESHOLD = 0.85;

/** @deprecated Préférer AUTO_CROP_CONFIDENCE_THRESHOLD */
export const IMPORT_BBOX_CONFIDENCE_THRESHOLD = AUTO_CROP_CONFIDENCE_THRESHOLD;

export interface DrawingBboxPixels {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface AutoCropDetection {
  bbox: WorkshopManualCropBox;
  confidence: number;
  reasons: string[];
  componentCount: number;
}

export type DrawingBboxDetection = AutoCropDetection & { reason: string };

interface Rgb {
  r: number;
  g: number;
  b: number;
}

interface BackgroundEstimate {
  color: Rgb;
  luminance: number;
  paperLevel: number;
  lumStd: number;
  alphaMean: number;
  transparent: boolean;
}

interface ComponentSummary {
  area: number;
  minX: number;
  minY: number;
  maxX: number;
  maxY: number;
  cx: number;
  cy: number;
}

const MAX_ANALYSIS_SIDE = 1024;
const MIN_COMPONENT_AREA_RATIO = 0.00025;
const PADDING_MIN_RATIO = 0.04;
const PADDING_MAX_RATIO = 0.08;

function percentile(values: number[], p: number): number {
  if (values.length === 0) return 240;
  const sorted = [...values].sort((a, b) => a - b);
  const idx = Math.floor((sorted.length - 1) * p);
  return sorted[idx] ?? sorted[sorted.length - 1] ?? 240;
}

function luminance(r: number, g: number, b: number): number {
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function estimateBackground(
  data: Uint8ClampedArray,
  width: number,
  height: number,
): BackgroundEstimate {
  const samples: { rgb: Rgb; lum: number; alpha: number }[] = [];
  const border = Math.max(1, Math.round(Math.min(width, height) * 0.02));
  const step = Math.max(1, Math.floor(Math.min(width, height) / 64));

  const push = (x: number, y: number) => {
    const idx = (y * width + x) * 4;
    const rgb = { r: data[idx]!, g: data[idx + 1]!, b: data[idx + 2]! };
    samples.push({
      rgb,
      lum: luminance(rgb.r, rgb.g, rgb.b),
      alpha: data[idx + 3]!,
    });
  };

  for (let x = 0; x < width; x += step) {
    for (let y = 0; y < border; y += step) push(x, y);
    for (let y = height - border; y < height; y += step) push(x, y);
  }
  for (let y = border; y < height - border; y += step) {
    for (let x = 0; x < border; x += step) push(x, y);
    for (let x = width - border; x < width; x += step) push(x, y);
  }

  const cornerSize = Math.min(8, border);
  for (const [cx, cy] of [
    [0, 0],
    [width - cornerSize, 0],
    [0, height - cornerSize],
    [width - cornerSize, height - cornerSize],
  ] as const) {
    for (let y = cy; y < cy + cornerSize; y += 1) {
      for (let x = cx; x < cx + cornerSize; x += 1) {
        if (x >= 0 && y >= 0 && x < width && y < height) push(x, y);
      }
    }
  }

  const mean = samples.reduce(
    (acc, sample) => ({
      r: acc.r + sample.rgb.r,
      g: acc.g + sample.rgb.g,
      b: acc.b + sample.rgb.b,
      lum: acc.lum + sample.lum,
      alpha: acc.alpha + sample.alpha,
    }),
    { r: 0, g: 0, b: 0, lum: 0, alpha: 0 },
  );
  const count = Math.max(1, samples.length);
  const color: Rgb = {
    r: mean.r / count,
    g: mean.g / count,
    b: mean.b / count,
  };
  const lumMean = mean.lum / count;
  const lumVariance =
    samples.reduce((sum, sample) => sum + (sample.lum - lumMean) ** 2, 0) / count;
  const alphaMean = mean.alpha / count;
  const transparent = alphaMean < 240 || samples.some((sample) => sample.alpha < 200);
  const borderLums = samples.map((sample) => sample.lum);
  const paperLevel = percentile(borderLums, 0.8);

  return {
    color,
    luminance: lumMean,
    paperLevel,
    lumStd: Math.sqrt(lumVariance),
    alphaMean,
    transparent,
  };
}

/** Seuil prototype — encre sombre sur fond clair (image_vectorizer). */
function adaptiveInkThreshold(paperLevel: number, lumStd: number): number {
  const primary = Math.min(
    Math.max(35, paperLevel - 22),
    paperLevel - 8,
  );
  const varianceGuard = Math.max(0, lumStd * 0.35);
  return Math.max(35, primary - varianceGuard);
}

function isInkPixel(
  data: Uint8ClampedArray,
  index: number,
  background: BackgroundEstimate,
  inkThreshold: number,
): boolean {
  const r = data[index]!;
  const g = data[index + 1]!;
  const b = data[index + 2]!;
  const a = data[index + 3]!;
  const lum = luminance(r, g, b);

  if (background.transparent) {
    if (a < 24) return false;
    if (a < 200 && lum > background.paperLevel - 18) return false;
    return lum < inkThreshold || a < 250;
  }

  if (a < 16) return false;
  return lum < inkThreshold;
}

function removeSmallComponents(
  mask: Uint8Array,
  width: number,
  height: number,
  minArea: number,
): Uint8Array {
  const visited = new Uint8Array(mask.length);
  const cleaned = new Uint8Array(mask.length);
  const stack: { x: number; y: number }[] = [];

  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const startIdx = y * width + x;
      if (!mask[startIdx] || visited[startIdx]) continue;

      stack.length = 0;
      stack.push({ x, y });
      const pixels: number[] = [];
      let area = 0;

      while (stack.length > 0) {
        const point = stack.pop()!;
        const idx = point.y * width + point.x;
        if (
          point.x < 0 ||
          point.y < 0 ||
          point.x >= width ||
          point.y >= height ||
          visited[idx] ||
          !mask[idx]
        ) {
          continue;
        }
        visited[idx] = 1;
        area += 1;
        pixels.push(idx);
        stack.push(
          { x: point.x + 1, y: point.y },
          { x: point.x - 1, y: point.y },
          { x: point.x, y: point.y + 1 },
          { x: point.x, y: point.y - 1 },
        );
      }

      if (area >= minArea) {
        for (const idx of pixels) cleaned[idx] = 1;
      }
    }
  }

  return cleaned;
}

const REASON_LABELS: Record<string, string> = {
  light_background_detected: "Fond clair détecté.",
  strong_foreground_contrast: "Bon contraste contenu / fond.",
  moderate_foreground_contrast: "Contraste modéré — vérifiez le cadrage.",
  weak_foreground_contrast: "Faible contraste entre le dessin et le fond.",
  low_background_variance: "Fond stable sur les bords.",
  moderate_background_variance: "Légères variations de fond détectées.",
  high_background_variance: "Fond irrégulier sur les bords.",
  content_clear_of_edges: "Le dessin est bien dégagé des bords.",
  content_near_edge: "Le dessin est proche d'un bord.",
  edge_touching: "Le dessin touche un bord — vérifiez le cadrage.",
  content_clipped: "Le contenu semble coupé par le bord de l'image.",
  multiple_shapes_grouped: "Plusieurs détails regroupés dans une seule zone.",
  multiple_shapes_ambiguous: "Plusieurs motifs détectés — vérifiez le regroupement.",
  single_coherent_group: "Un groupe cohérent détecté.",
  tiny_content: "Motif très petit — agrandissez ou recadrez.",
  oversized_content: "Motif très grand — fond possiblement complexe.",
  low_noise: "Peu de bruit autour du motif.",
  moderate_noise: "Quelques artefacts détectés autour du dessin.",
  high_noise: "Beaucoup de bruit autour du motif.",
  no_content_detected: "Aucun motif clair détecté — recadrage manuel conseillé.",
};

function reasonLabel(code: string): string {
  return REASON_LABELS[code] ?? code;
}

function findComponents(
  mask: Uint8Array,
  width: number,
  height: number,
  minArea: number,
): ComponentSummary[] {
  const visited = new Uint8Array(mask.length);
  const components: ComponentSummary[] = [];

  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const startIdx = y * width + x;
      if (!mask[startIdx] || visited[startIdx]) continue;

      const stack = [{ x, y }];
      let area = 0;
      let sumX = 0;
      let sumY = 0;
      let minX = x;
      let minY = y;
      let maxX = x;
      let maxY = y;

      while (stack.length > 0) {
        const point = stack.pop()!;
        const idx = point.y * width + point.x;
        if (
          point.x < 0 ||
          point.y < 0 ||
          point.x >= width ||
          point.y >= height ||
          visited[idx] ||
          !mask[idx]
        ) {
          continue;
        }
        visited[idx] = 1;
        area += 1;
        sumX += point.x;
        sumY += point.y;
        if (point.x < minX) minX = point.x;
        if (point.y < minY) minY = point.y;
        if (point.x > maxX) maxX = point.x;
        if (point.y > maxY) maxY = point.y;
        stack.push(
          { x: point.x + 1, y: point.y },
          { x: point.x - 1, y: point.y },
          { x: point.x, y: point.y + 1 },
          { x: point.x, y: point.y - 1 },
        );
      }

      if (area >= minArea) {
        components.push({
          area,
          minX,
          minY,
          maxX,
          maxY,
          cx: sumX / area,
          cy: sumY / area,
        });
      }
    }
  }

  components.sort((a, b) => b.area - a.area);
  return components;
}

function unionBbox(components: ComponentSummary[]): DrawingBboxPixels | null {
  if (components.length === 0) return null;
  let minX = Infinity;
  let minY = Infinity;
  let maxX = -1;
  let maxY = -1;
  for (const component of components) {
    if (component.minX < minX) minX = component.minX;
    if (component.minY < minY) minY = component.minY;
    if (component.maxX > maxX) maxX = component.maxX;
    if (component.maxY > maxY) maxY = component.maxY;
  }
  if (maxX < minX || maxY < minY) return null;
  return {
    x: minX,
    y: minY,
    width: maxX - minX + 1,
    height: maxY - minY + 1,
  };
}

function padBbox(
  bbox: DrawingBboxPixels,
  width: number,
  height: number,
): DrawingBboxPixels {
  const padRatio = Math.min(
    PADDING_MAX_RATIO,
    Math.max(PADDING_MIN_RATIO, Math.max(bbox.width, bbox.height) / Math.max(width, height)),
  );
  const padX = Math.max(2, Math.round(bbox.width * padRatio));
  const padY = Math.max(2, Math.round(bbox.height * padRatio));
  const x = Math.max(0, bbox.x - padX);
  const y = Math.max(0, bbox.y - padY);
  const right = Math.min(width, bbox.x + bbox.width + padX);
  const bottom = Math.min(height, bbox.y + bbox.height + padY);
  return {
    x,
    y,
    width: right - x,
    height: bottom - y,
  };
}

function pixelsToCrop(box: DrawingBboxPixels, width: number, height: number): WorkshopManualCropBox {
  return clampImageCrop({
    x: box.x / width,
    y: box.y / height,
    width: box.width / width,
    height: box.height / height,
  });
}

export interface AutoCropAnalysisResult extends AutoCropDetection {
  rawBbox: DrawingBboxPixels | null;
  paddedBboxPixels: DrawingBboxPixels | null;
  mask: Uint8Array;
  width: number;
  height: number;
  components: ComponentSummary[];
  decision: "auto_approved" | "crop_required";
  background: BackgroundEstimate;
  inkThreshold: number;
}

function analyzeImageData(
  data: Uint8ClampedArray,
  width: number,
  height: number,
): AutoCropAnalysisResult {
  const background = estimateBackground(data, width, height);
  const inkThreshold = adaptiveInkThreshold(background.paperLevel, background.lumStd);
  const mask = new Uint8Array(width * height);
  let contentPixels = 0;

  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const idx = (y * width + x) * 4;
      if (isInkPixel(data, idx, background, inkThreshold)) {
        mask[y * width + x] = 1;
        contentPixels += 1;
      }
    }
  }

  const minArea = Math.max(8, Math.round(width * height * MIN_COMPONENT_AREA_RATIO));
  const cleaned = removeSmallComponents(mask, width, height, minArea);
  const components = findComponents(cleaned, width, height, minArea);

  let noisePixels = Math.max(0, contentPixels - cleaned.reduce((sum, v) => sum + v, 0));

  const rawBbox = unionBbox(components);
  if (!rawBbox) {
    const fallback = clampImageCrop({ x: 0.1, y: 0.1, width: 0.8, height: 0.8 });
    const reasons = ["no_content_detected"];
    return {
      bbox: fallback,
      confidence: 0.22,
      reasons,
      reason: reasonLabel(reasons[0]!),
      componentCount: 0,
      rawBbox: null,
      paddedBboxPixels: null,
      mask: cleaned,
      width,
      height,
      components: [],
      decision: "crop_required",
      background,
      inkThreshold,
    };
  }

  const paddedBbox = padBbox(rawBbox, width, height);
  const crop = pixelsToCrop(paddedBbox, width, height);

  const contentLumSamples: number[] = [];
  for (let y = rawBbox.y; y < rawBbox.y + rawBbox.height; y += 2) {
    for (let x = rawBbox.x; x < rawBbox.x + rawBbox.width; x += 2) {
      if (!cleaned[y * width + x]) continue;
      const idx = (y * width + x) * 4;
      contentLumSamples.push(luminance(data[idx]!, data[idx + 1]!, data[idx + 2]!));
    }
  }
  const contentLumMean =
    contentLumSamples.reduce((sum, value) => sum + value, 0) /
    Math.max(1, contentLumSamples.length);
  const contrast = Math.abs(contentLumMean - background.paperLevel) / 255;

  const reasons: string[] = [];
  let score = 1;

  if (background.paperLevel >= 180) {
    reasons.push("light_background_detected");
  }

  if (contrast < 0.12) {
    score -= 0.35;
    reasons.push("weak_foreground_contrast");
  } else if (contrast < 0.2) {
    score -= 0.15;
    reasons.push("moderate_foreground_contrast");
  } else {
    reasons.push("strong_foreground_contrast");
  }

  if (background.lumStd > 22) {
    score -= 0.28;
    reasons.push("high_background_variance");
  } else if (background.lumStd > 12) {
    score -= 0.1;
    reasons.push("moderate_background_variance");
  } else {
    reasons.push("low_background_variance");
  }

  const marginLeft = paddedBbox.x / width;
  const marginTop = paddedBbox.y / height;
  const marginRight = 1 - (paddedBbox.x + paddedBbox.width) / width;
  const marginBottom = 1 - (paddedBbox.y + paddedBbox.height) / height;
  const minMargin = Math.min(marginLeft, marginTop, marginRight, marginBottom);

  if (minMargin < 0.02 || rawBbox.x <= 1 || rawBbox.y <= 1) {
    score -= 0.32;
    reasons.push("edge_touching");
  } else if (minMargin < 0.05) {
    score -= 0.14;
    reasons.push("content_near_edge");
  } else {
    reasons.push("content_clear_of_edges");
  }

  const fillRatio = (paddedBbox.width * paddedBbox.height) / (width * height);
  if (fillRatio > 0.7) {
    score -= 0.25;
    reasons.push("oversized_content");
  } else if (fillRatio < 0.03) {
    score -= 0.28;
    reasons.push("tiny_content");
  }

  const noiseRatio = noisePixels / Math.max(1, contentPixels);
  if (noiseRatio > 0.35) {
    score -= 0.3;
    reasons.push("high_noise");
  } else if (noiseRatio > 0.18) {
    score -= 0.12;
    reasons.push("moderate_noise");
  } else {
    reasons.push("low_noise");
  }

  if (components.length >= 2) {
    const primary = components[0]!;
    const secondary = components[1]!;
    const sizeRatio = secondary.area / Math.max(1, primary.area);
    const dx = (secondary.cx - primary.cx) / width;
    const dy = (secondary.cy - primary.cy) / height;
    const spread = Math.sqrt(dx * dx + dy * dy);
    if (sizeRatio > 0.18 && spread > 0.18) {
      score -= 0.1;
      reasons.push("multiple_shapes_ambiguous");
    } else {
      reasons.push("multiple_shapes_grouped");
    }
  } else if (components.length === 1) {
    reasons.push("single_coherent_group");
  }

  const clipped =
    rawBbox.x <= 0 ||
    rawBbox.y <= 0 ||
    rawBbox.x + rawBbox.width >= width - 1 ||
    rawBbox.y + rawBbox.height >= height - 1;
  if (clipped) {
    score -= 0.18;
    reasons.push("content_clipped");
  }

  const confidence = Math.max(0, Math.min(1, Math.round(score * 100) / 100));
  const decision =
    confidence >= AUTO_CROP_CONFIDENCE_THRESHOLD ? "auto_approved" : "crop_required";

  const primaryReason =
    reasons.find((code) => code.includes("contrast")) ??
    reasons.find((code) => code.includes("edge")) ??
    reasons[0] ??
    "single_coherent_group";

  return {
    bbox: crop,
    confidence,
    reasons,
    reason: reasonLabel(primaryReason),
    componentCount: components.length,
    rawBbox,
    paddedBboxPixels: paddedBbox,
    mask: cleaned,
    width,
    height,
    components,
    decision,
    background,
    inkThreshold,
  };
}

/** Analyse ImageData (tests) ou canvas côté client. */
export function detectDrawingBboxFromImageData(
  data: Uint8ClampedArray,
  width: number,
  height: number,
): DrawingBboxDetection {
  const result = analyzeImageData(data, width, height);
  return {
    bbox: result.bbox,
    confidence: result.confidence,
    reasons: result.reasons,
    reason: result.reason,
    componentCount: result.componentCount,
  };
}

export function analyzeDrawingBboxFromImageData(
  data: Uint8ClampedArray,
  width: number,
  height: number,
): AutoCropAnalysisResult {
  return analyzeImageData(data, width, height);
}

export async function detectDrawingBboxFromFile(file: File): Promise<DrawingBboxDetection> {
  if (typeof document === "undefined") {
    const reasons = ["Analyse locale indisponible."];
    return {
      bbox: clampImageCrop({ x: 0.1, y: 0.1, width: 0.8, height: 0.8 }),
      confidence: 0.5,
      reasons,
      reason: reasons[0]!,
      componentCount: 0,
    };
  }

  const objectUrl = URL.createObjectURL(file);
  try {
    const image = await loadImage(objectUrl);
    const scale = Math.min(1, MAX_ANALYSIS_SIDE / Math.max(image.naturalWidth, image.naturalHeight));
    const width = Math.max(1, Math.round(image.naturalWidth * scale));
    const height = Math.max(1, Math.round(image.naturalHeight * scale));

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    if (!ctx) {
      const reasons = ["Canvas indisponible."];
      return {
        bbox: clampImageCrop({ x: 0.1, y: 0.1, width: 0.8, height: 0.8 }),
        confidence: 0.5,
        reasons,
        reason: reasons[0]!,
        componentCount: 0,
      };
    }
    ctx.drawImage(image, 0, 0, width, height);
    const imageData = ctx.getImageData(0, 0, width, height);
    return detectDrawingBboxFromImageData(imageData.data, width, height);
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error("IMAGE_LOAD_FAILED"));
    image.src = src;
  });
}

export function isHighConfidenceDetection(
  detection: DrawingBboxDetection,
  threshold: number = AUTO_CROP_CONFIDENCE_THRESHOLD,
): boolean {
  return detection.confidence >= threshold;
}
