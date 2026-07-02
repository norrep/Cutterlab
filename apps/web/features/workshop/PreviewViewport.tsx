"use client";

import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { ProductViewer } from "@/features/product-viewer";
import { VIEWER_BACKGROUND } from "@/features/product-viewer/config/viewer-config";

const WORKSHOP_SAMPLE_MODEL = "/preview/sample-cutter.stl";

interface PreviewViewportProps {
  hasDrawing: boolean;
}

export function PreviewViewport({ hasDrawing }: PreviewViewportProps) {
  return (
    <SurfaceCard
      data-component="preview-viewport"
      padding="none"
      className="flex min-h-[380px] flex-col overflow-hidden md:min-h-[420px] lg:min-h-0 lg:aspect-[5/4] xl:aspect-[3/2]"
    >
      <div className="relative flex flex-1 flex-col" style={{ background: VIEWER_BACKGROUND }}>
        {hasDrawing ? (
          <ProductViewer modelUrl={WORKSHOP_SAMPLE_MODEL} className="h-full" />
        ) : (
          <div
            data-preview-placeholder
            className="flex flex-1 flex-col items-center justify-center gap-4 px-8 text-center"
          >
            <span className="flex h-16 w-16 items-center justify-center rounded-full border border-dashed border-accent-lime/25 bg-accent-lime/8 text-2xl text-foreground/50">
              ◻
            </span>
            <p className="text-lg font-medium text-foreground">Votre outil en 3D</p>
            <p className="text-sm text-foreground/55">
              Importez un dessin depuis l&apos;accueil pour voir la preview de votre outil.
            </p>
          </div>
        )}
      </div>
    </SurfaceCard>
  );
}
