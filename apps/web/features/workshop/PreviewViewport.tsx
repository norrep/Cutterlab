"use client";

import { useEffect, useState } from "react";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { ProductViewer } from "@/features/product-viewer";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import { VIEWER_SURFACE_GRADIENT } from "@/features/product-viewer/config/viewer-config";

const WORKSHOP_PREVIEW_MANIFEST_URL = "/preview/sample-cutter.preview.json";

interface PreviewViewportProps {
  hasDrawing: boolean;
}

export function PreviewViewport({ hasDrawing }: PreviewViewportProps) {
  const [manifest, setManifest] = useState<PreviewAssetView | null>(null);

  useEffect(() => {
    if (!hasDrawing) return;

    let cancelled = false;

    fetch(WORKSHOP_PREVIEW_MANIFEST_URL)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Manifest preview introuvable (${response.status})`);
        }
        return response.json() as Promise<PreviewAssetView>;
      })
      .then((data) => {
        if (!cancelled) setManifest(data);
      })
      .catch(() => {
        if (!cancelled) setManifest(null);
      });

    return () => {
      cancelled = true;
    };
  }, [hasDrawing]);

  const preview = hasDrawing ? manifest : null;

  return (
    <SurfaceCard
      data-component="preview-viewport"
      padding="none"
      className="flex min-h-[380px] flex-col overflow-hidden md:min-h-[420px] lg:min-h-0 lg:aspect-[5/4] xl:aspect-[3/2]"
    >
      <div className="relative flex flex-1 flex-col" style={{ background: VIEWER_SURFACE_GRADIENT }}>
        {hasDrawing && preview ? (
          <ProductViewer preview={preview} className="h-full" />
        ) : hasDrawing ? (
          <div className="flex flex-1 flex-col items-center justify-center gap-3 px-8 text-center">
            <div
              className="h-7 w-7 animate-pulse rounded-full bg-accent-lime/20"
              aria-hidden
            />
            <p className="text-xs font-medium text-foreground/50">
              Préparation de l&apos;aperçu…
            </p>
          </div>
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
