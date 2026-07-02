"use client";

import dynamic from "next/dynamic";
import { useCallback, useState } from "react";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { PreviewToolbar } from "@/features/workshop/preview/PreviewToolbar";
import { PreviewDebugBanner } from "@/features/workshop/preview/PreviewDebugBanner";
import {
  PREVIEW_BACKGROUND,
  type PreviewLoadStatus,
} from "@/features/workshop/preview/preview-config";
import { usePreviewCamera } from "@/features/workshop/preview/usePreviewCamera";
import { ds } from "@/lib/ds";

const PreviewScene = dynamic(
  () =>
    import("@/features/workshop/preview/PreviewScene").then((mod) => mod.PreviewScene),
  {
    ssr: false,
    loading: () => (
      <div
        className="absolute inset-0 flex items-center justify-center"
        style={{ background: PREVIEW_BACKGROUND }}
      >
        <div
          className="h-8 w-8 animate-pulse rounded-full bg-accent-lime/25"
          aria-hidden
        />
      </div>
    ),
  },
);

interface PreviewViewportProps {
  hasDrawing: boolean;
}

export function PreviewViewport({ hasDrawing }: PreviewViewportProps) {
  const { controlsRef, modelRotationY, rotate, zoomIn, reset } = usePreviewCamera();
  const [loadStatus, setLoadStatus] = useState<PreviewLoadStatus>("loading");
  const [loadDetail, setLoadDetail] = useState<string>();

  const handleStatusChange = useCallback((status: PreviewLoadStatus, detail?: string) => {
    setLoadStatus(status);
    if (detail) setLoadDetail(detail);
  }, []);

  return (
    <SurfaceCard
      data-component="preview-viewport"
      padding="none"
      className="flex min-h-[380px] flex-col overflow-hidden md:min-h-[420px] lg:min-h-0 lg:aspect-[5/4] xl:aspect-[3/2]"
    >
      <div className="relative flex flex-1 flex-col" style={{ background: PREVIEW_BACKGROUND }}>
        {hasDrawing ? (
          <div
            data-preview-live="preview3d"
            data-preview-r3f-slot="true"
            className="relative min-h-[360px] flex-1"
          >
            <div className="absolute inset-0">
              <PreviewScene
                controlsRef={controlsRef}
                modelRotationY={modelRotationY}
                onStatusChange={handleStatusChange}
              />
            </div>
            <PreviewDebugBanner status={loadStatus} detail={loadDetail} />
            {loadStatus === "loading" ? (
              <div
                data-preview-loading
                className="pointer-events-none absolute inset-x-0 top-1/2 z-10 flex -translate-y-1/2 justify-center"
                aria-live="polite"
              >
                <p className="rounded-full border border-border/70 bg-surface/90 px-4 py-2 text-xs font-medium text-foreground/70 shadow-card backdrop-blur-sm">
                  Préparation de la preview 3D…
                </p>
              </div>
            ) : null}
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
          <PreviewToolbar onRotate={rotate} onZoom={zoomIn} onReset={reset} />
        ) : null}
      </div>
    </SurfaceCard>
  );
}
