import {
  analyzeDrawingBboxFromImageData,
  AUTO_CROP_CONFIDENCE_THRESHOLD,
  detectDrawingBboxFromImageData,
  isHighConfidenceDetection,
} from "./detect-drawing-bbox";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function fillCanvas(
  width: number,
  height: number,
  bg: [number, number, number],
  draw?: (set: (x: number, y: number, rgb?: [number, number, number]) => void) => void,
) {
  const data = new Uint8ClampedArray(width * height * 4);
  for (let i = 0; i < data.length; i += 4) {
    data[i] = bg[0];
    data[i + 1] = bg[1];
    data[i + 2] = bg[2];
    data[i + 3] = 255;
  }
  const set = (x: number, y: number, rgb: [number, number, number] = [0, 0, 0]) => {
    if (x < 0 || y < 0 || x >= width || y >= height) return;
    const idx = (y * width + x) * 4;
    data[idx] = rgb[0];
    data[idx + 1] = rgb[1];
    data[idx + 2] = rgb[2];
    data[idx + 3] = 255;
  };
  draw?.(set);
  return { data, width, height };
}

function stampRect(
  data: Uint8ClampedArray,
  width: number,
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  rgb: [number, number, number] = [0, 0, 0],
) {
  for (let y = y0; y <= y1; y += 1) {
    for (let x = x0; x <= x1; x += 1) {
      const idx = (y * width + x) * 4;
      data[idx] = rgb[0];
      data[idx + 1] = rgb[1];
      data[idx + 2] = rgb[2];
      data[idx + 3] = 255;
    }
  }
}

// 1. Ligne noire simple sur blanc → auto
const simpleLine = fillCanvas(240, 180, [255, 255, 255], (set) => {
  for (let x = 40; x < 200; x += 1) {
    const y = Math.round(90 + Math.sin((x - 40) / 18) * 28);
    for (let dy = -2; dy <= 2; dy += 1) set(x, y + dy);
  }
});
const simpleResult = detectDrawingBboxFromImageData(simpleLine.data, simpleLine.width, simpleLine.height);
assert(isHighConfidenceDetection(simpleResult), "simple dark arc on white auto-approved");
assert(simpleResult.reasons.includes("strong_foreground_contrast"), "contrast reason code");

// 2. Gris foncé sur fond crème
const cream = fillCanvas(200, 200, [245, 235, 210]);
stampRect(cream.data, 200, 60, 70, 140, 130, [55, 55, 55]);
const creamResult = detectDrawingBboxFromImageData(cream.data, 200, 200);
assert(isHighConfidenceDetection(creamResult), "dark gray on cream auto-approved");

// 3. Détails intérieurs conservés
const interior = fillCanvas(180, 180, [255, 255, 255]);
stampRect(interior.data, 180, 40, 40, 140, 140, [0, 0, 0]);
stampRect(interior.data, 180, 70, 70, 110, 110, [255, 255, 255]);
stampRect(interior.data, 180, 82, 82, 98, 98, [0, 0, 0]);
const interiorResult = detectDrawingBboxFromImageData(interior.data, 180, 180);
assert(interiorResult.componentCount >= 1, "interior details kept in mask union");
assert(interiorResult.bbox.width > 0.35, "bbox around outer ring");

// 4. Plusieurs formes → bbox globale
const dual = fillCanvas(220, 160, [255, 255, 255]);
stampRect(dual.data, 220, 15, 40, 65, 120);
stampRect(dual.data, 220, 150, 40, 205, 120);
const dualResult = detectDrawingBboxFromImageData(dual.data, 220, 160);
assert(dualResult.componentCount >= 2, "multiple shapes detected");
assert(dualResult.bbox.width > 0.7, "global bbox spans shapes");

// 5. Proche bord → crop
const edge = fillCanvas(180, 180, [255, 255, 255]);
stampRect(edge.data, 180, 0, 70, 28, 110);
const edgeResult = detectDrawingBboxFromImageData(edge.data, 180, 180);
assert(edgeResult.confidence < AUTO_CROP_CONFIDENCE_THRESHOLD, "edge touching requires crop");
assert(edgeResult.reasons.includes("edge_touching"), "edge reason code");

// 6. PNG transparent
const transparent = new Uint8ClampedArray(120 * 120 * 4);
for (let i = 0; i < transparent.length; i += 4) transparent[i + 3] = 0;
for (let x = 30; x < 90; x += 1) {
  for (let y = 45; y < 75; y += 1) {
    const idx = (y * 120 + x) * 4;
    transparent[idx] = 20;
    transparent[idx + 1] = 20;
    transparent[idx + 2] = 20;
    transparent[idx + 3] = 255;
  }
}
const transparentResult = detectDrawingBboxFromImageData(transparent, 120, 120);
assert(transparentResult.bbox.width < 0.65, "transparent png bbox around ink");

const analysis = analyzeDrawingBboxFromImageData(simpleLine.data, simpleLine.width, simpleLine.height);
assert(analysis.decision === "auto_approved", "analysis decision auto");
assert(analysis.inkThreshold > 0, "ink threshold exported");
assert(analysis.background.paperLevel > 200, "paper level on white background");

console.info("detect-drawing-bbox.test.ts OK");
