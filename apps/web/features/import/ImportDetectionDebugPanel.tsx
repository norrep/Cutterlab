"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  analyzeDrawingBboxFromImageData,
  AUTO_CROP_CONFIDENCE_THRESHOLD,
  type AutoCropAnalysisResult,
} from "@/features/import/detect-drawing-bbox";

function renderMaskPreview(
  canvas: HTMLCanvasElement,
  analysis: AutoCropAnalysisResult,
  source: ImageData,
) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  canvas.width = analysis.width;
  canvas.height = analysis.height;
  const output = ctx.createImageData(analysis.width, analysis.height);
  for (let i = 0; i < analysis.mask.length; i += 1) {
    const base = i * 4;
    if (analysis.mask[i]) {
      output.data[base] = 30;
      output.data[base + 1] = 200;
      output.data[base + 2] = 120;
      output.data[base + 3] = 180;
    } else {
      output.data[base] = source.data[base] ?? 255;
      output.data[base + 1] = source.data[base + 1] ?? 255;
      output.data[base + 2] = source.data[base + 2] ?? 255;
      output.data[base + 3] = 40;
    }
  }
  ctx.putImageData(output, 0, 0);
}

function renderBboxPreview(canvas: HTMLCanvasElement, analysis: AutoCropAnalysisResult, source: ImageData) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  canvas.width = analysis.width;
  canvas.height = analysis.height;
  ctx.putImageData(source, 0, 0);
  const drawBox = (box: { x: number; y: number; width: number; height: number }, color: string) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.strokeRect(box.x, box.y, box.width, box.height);
  };
  if (analysis.rawBbox) drawBox(analysis.rawBbox, "#ff4d4d");
  if (analysis.paddedBboxPixels) drawBox(analysis.paddedBboxPixels, "#38d66b");
}

export function ImportDetectionDebugPanel() {
  const [analysis, setAnalysis] = useState<AutoCropAnalysisResult | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);
  const maskRef = useRef<HTMLCanvasElement>(null);
  const bboxRef = useRef<HTMLCanvasElement>(null);
  const sourceRef = useRef<ImageData | null>(null);

  const analyzeFile = useCallback(async (file: File) => {
    const objectUrl = URL.createObjectURL(file);
    try {
      const image = await new Promise<HTMLImageElement>((resolve, reject) => {
        const img = new Image();
        img.onload = () => resolve(img);
        img.onerror = () => reject(new Error("IMAGE_LOAD_FAILED"));
        img.src = objectUrl;
      });
      const maxSide = 1024;
      const scale = Math.min(1, maxSide / Math.max(image.naturalWidth, image.naturalHeight));
      const width = Math.max(1, Math.round(image.naturalWidth * scale));
      const height = Math.max(1, Math.round(image.naturalHeight * scale));
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      if (!ctx) return;
      ctx.drawImage(image, 0, 0, width, height);
      const imageData = ctx.getImageData(0, 0, width, height);
      sourceRef.current = imageData;
      const result = analyzeDrawingBboxFromImageData(imageData.data, width, height);
      setAnalysis(result);
      setFileName(file.name);
    } finally {
      URL.revokeObjectURL(objectUrl);
    }
  }, []);

  useEffect(() => {
    if (!analysis || !sourceRef.current) return;
    if (maskRef.current) renderMaskPreview(maskRef.current, analysis, sourceRef.current);
    if (bboxRef.current) renderBboxPreview(bboxRef.current, analysis, sourceRef.current);
  }, [analysis]);

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-6 p-6">
      <header className="space-y-2">
        <h1 className="text-2xl font-semibold text-foreground">Import Detection Debug</h1>
        <p className="text-sm text-foreground/60">
          Dev-only — visualise masque, composants, bbox et décision auto/crop.
        </p>
      </header>

      <input
        type="file"
        accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
        onChange={(event) => {
          const file = event.target.files?.[0];
          if (file) void analyzeFile(file);
        }}
        className="text-sm"
      />

      {analysis ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="space-y-3">
            <h2 className="text-sm font-medium text-foreground">Masque détecté</h2>
            <canvas ref={maskRef} className="max-w-full rounded border border-border bg-black" />
          </div>
          <div className="space-y-3">
            <h2 className="text-sm font-medium text-foreground">BBox brute (rouge) + padding (vert)</h2>
            <canvas ref={bboxRef} className="max-w-full rounded border border-border bg-black" />
          </div>
          <div className="space-y-2 rounded border border-border p-4 text-sm lg:col-span-2">
            <p>
              <strong>Fichier :</strong> {fileName}
            </p>
            <p>
              <strong>Fond estimé (paperLevel) :</strong>{" "}
              {Math.round(analysis.background.paperLevel)} (σ {analysis.background.lumStd.toFixed(1)})
            </p>
            <p>
              <strong>Seuil encre :</strong> {Math.round(analysis.inkThreshold)}
            </p>
            <p>
              <strong>Confiance :</strong> {analysis.confidence} (seuil {AUTO_CROP_CONFIDENCE_THRESHOLD})
            </p>
            <p>
              <strong>Composants :</strong> {analysis.componentCount}
            </p>
            <p>
              <strong>Décision :</strong> {analysis.decision}
            </p>
            <p>
              <strong>BBox normalisée :</strong>{" "}
              {JSON.stringify(analysis.bbox)}
            </p>
            <div>
              <strong>Raisons :</strong>
              <ul className="mt-1 list-disc pl-5 text-foreground/70">
                {analysis.reasons.map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      ) : (
        <p className="text-sm text-foreground/50">Importez une image raster pour lancer l&apos;analyse.</p>
      )}
    </div>
  );
}
