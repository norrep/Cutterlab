"use client";

import { useState } from "react";
import { MockTool3dVisual } from "@/features/home/demo-pipeline-media";
import { BrandBadge } from "@/components/visuals/BrandBadge";

interface PreviewViewportProps {
  hasDrawing: boolean;
}

export function PreviewViewport({ hasDrawing }: PreviewViewportProps) {
  const [rotation, setRotation] = useState(0);
  const [zoom, setZoom] = useState(1);

  function handleRotate() {
    setRotation((value) => (value + 45) % 360);
  }

  function handleZoomIn() {
    setZoom((value) => Math.min(value + 0.15, 1.6));
  }

  function handleReset() {
    setRotation(0);
    setZoom(1);
  }

  return (
    <section
      data-component="preview-viewport"
      className="flex min-h-[360px] flex-col overflow-hidden rounded-card border border-border bg-surface shadow-card md:min-h-[520px] lg:min-h-[calc(100vh-8rem)]"
    >
      <div className="relative flex flex-1 flex-col bg-gradient-to-b from-background to-[#F5F0E8]/40">
        {hasDrawing ? (
          <div
            data-preview-live="preview3d"
            data-preview-r3f-slot="true"
            className="relative flex flex-1 items-center justify-center overflow-hidden p-6 md:p-10"
            style={{
              transform: `scale(${zoom})`,
              transition: "transform 200ms ease",
            }}
          >
            <div
              className="h-full w-full max-w-2xl transition-transform duration-500 ease-out"
              style={{ transform: `rotateY(${rotation}deg)` }}
            >
              <MockTool3dVisual />
            </div>
            <div className="pointer-events-none absolute bottom-5 right-5">
              <BrandBadge />
            </div>
          </div>
        ) : (
          <div
            data-preview-placeholder
            className="flex flex-1 flex-col items-center justify-center gap-4 px-8 text-center"
          >
            <span className="flex h-16 w-16 items-center justify-center rounded-full border border-dashed border-accent-lime/35 bg-accent-lime/10 text-2xl text-foreground/50">
              ◻
            </span>
            <div className="max-w-sm space-y-2">
              <p className="text-lg font-medium text-foreground">
                Votre outil en 3D
              </p>
              <p className="text-sm leading-relaxed text-foreground/55">
                Importez un dessin depuis l&apos;accueil pour voir la preview de
                votre outil.
              </p>
            </div>
          </div>
        )}

        {hasDrawing ? (
          <div
            data-component="preview-controls"
            className="absolute bottom-4 left-1/2 flex -translate-x-1/2 gap-2 rounded-full border border-border bg-surface/95 p-1.5 shadow-elevated backdrop-blur-sm"
          >
            <button
              type="button"
              data-preview-control="rotate"
              onClick={handleRotate}
              className="rounded-full px-4 py-2 text-xs font-medium text-foreground transition-colors hover:bg-accent-lime/15 md:text-sm"
            >
              Pivoter
            </button>
            <button
              type="button"
              data-preview-control="zoom"
              onClick={handleZoomIn}
              className="rounded-full px-4 py-2 text-xs font-medium text-foreground transition-colors hover:bg-accent-lime/15 md:text-sm"
            >
              Zoom
            </button>
            <button
              type="button"
              data-preview-control="reset"
              onClick={handleReset}
              className="rounded-full px-4 py-2 text-xs font-medium text-foreground transition-colors hover:bg-accent-lime/15 md:text-sm"
            >
              Réinitialiser
            </button>
          </div>
        ) : null}
      </div>
    </section>
  );
}
