"use client";

import dynamic from "next/dynamic";
import { useCallback, useState } from "react";
import { cn } from "@/lib/cn";
import { ViewerStoreProvider } from "@/features/product-viewer/state/viewer-store";
import { ProductViewerToolbar } from "@/features/product-viewer/toolbar/ProductViewerToolbar";
import { VIEWER_BACKGROUND } from "@/features/product-viewer/config/viewer-config";

const ProductViewerCanvas = dynamic(
  () =>
    import("@/features/product-viewer/ProductViewerCanvas").then(
      (mod) => mod.ProductViewerCanvas,
    ),
  {
    ssr: false,
    loading: () => (
      <div
        className="absolute inset-0 flex items-center justify-center"
        style={{ background: VIEWER_BACKGROUND }}
      >
        <div
          className="h-8 w-8 animate-pulse rounded-full bg-accent-lime/20"
          aria-hidden
        />
      </div>
    ),
  },
);

export interface ProductViewerProps {
  modelUrl: string;
  className?: string;
}

/**
 * Viewer produit Cutterlab — composant indépendant.
 * Phase 1 : reçoit uniquement modelUrl et affiche le modèle.
 */
export function ProductViewer({ modelUrl, className }: ProductViewerProps) {
  const [isFramed, setIsFramed] = useState(false);
  const handleFramed = useCallback(() => setIsFramed(true), []);

  return (
    <ViewerStoreProvider>
      <div className={cn("flex h-full min-h-0 flex-col", className)}>
        <div className="relative min-h-0 flex-1">
          <div
            className={cn(
              "absolute inset-0 transition-opacity duration-500 ease-out",
              isFramed ? "opacity-100" : "opacity-0",
            )}
            aria-hidden={!isFramed}
          >
            <ProductViewerCanvas modelUrl={modelUrl} onFramed={handleFramed} />
          </div>

          {!isFramed ? (
            <div
              className="pointer-events-none absolute inset-0 z-10 flex flex-col items-center justify-center gap-3"
              aria-live="polite"
            >
              <div
                className="h-7 w-7 animate-pulse rounded-full bg-accent-lime/20"
                aria-hidden
              />
              <p className="text-xs font-medium text-foreground/50">
                Préparation de l&apos;aperçu…
              </p>
            </div>
          ) : null}
        </div>

        <div className="shrink-0 border-t border-border/30 px-3 py-2.5">
          <ProductViewerToolbar />
        </div>
      </div>
    </ViewerStoreProvider>
  );
}
