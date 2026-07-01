"use client";

import { useState } from "react";
import { MockTool3dVisual } from "@/features/home/demo-pipeline-media";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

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
    <SurfaceCard
      data-component="preview-viewport"
      padding="none"
      className="flex min-h-[420px] flex-col overflow-hidden md:min-h-[580px] lg:min-h-[calc(100vh-7rem)]"
    >
      <div className="relative flex flex-1 flex-col bg-background">
        {hasDrawing ? (
          <div
            data-preview-live="preview3d"
            data-preview-r3f-slot="true"
            className="relative flex flex-1 items-center justify-center overflow-hidden"
          >
            <div
              className="relative flex h-full w-full items-center justify-center px-4 py-10 md:px-8 md:py-14"
              style={{
                transform: `scale(${zoom})`,
                transition: "transform 200ms ease",
              }}
            >
              <div
                className="h-[min(52vh,560px)] w-full max-w-4xl transition-transform duration-500 ease-out [&>div>div.absolute]:hidden [&_svg]:!h-full [&_svg]:!max-h-none [&_svg]:!max-w-none [&_svg]:w-full"
                style={{ transform: `rotateY(${rotation}deg)` }}
              >
                <MockTool3dVisual />
              </div>
            </div>
          </div>
        ) : (
          <div
            data-preview-placeholder
            className="flex flex-1 flex-col items-center justify-center gap-4 px-8 text-center"
          >
            <span className="flex h-16 w-16 items-center justify-center rounded-full border border-dashed border-accent-lime/25 bg-accent-lime/8 text-2xl text-foreground/50">
              ◻
            </span>
            <div className="max-w-sm space-y-2">
              <p className="text-lg font-medium text-foreground">Votre outil en 3D</p>
              <p className={ds.text.body}>
                Importez un dessin depuis l&apos;accueil pour voir la preview de votre outil.
              </p>
            </div>
          </div>
        )}

        {hasDrawing ? (
          <div
            data-component="preview-controls"
            className="absolute bottom-5 left-1/2 flex -translate-x-1/2 gap-2 rounded-full border border-border bg-surface/95 p-1.5 shadow-elevated backdrop-blur-sm"
          >
            {(
              [
                { id: "rotate", label: "Pivoter", onClick: handleRotate },
                { id: "zoom", label: "Zoom", onClick: handleZoomIn },
                { id: "reset", label: "Réinitialiser", onClick: handleReset },
              ] as const
            ).map((control) => (
              <button
                key={control.id}
                type="button"
                data-preview-control={control.id}
                onClick={control.onClick}
                className={cn(
                  "rounded-full px-4 py-2 text-xs font-medium text-foreground md:text-sm",
                  ds.transition,
                  "hover:bg-accent-lime/10",
                  ds.focusRing,
                )}
              >
                {control.label}
              </button>
            ))}
          </div>
        ) : null}
      </div>
    </SurfaceCard>
  );
}
