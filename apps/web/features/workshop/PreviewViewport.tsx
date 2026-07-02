"use client";

import dynamic from "next/dynamic";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";
import { usePreviewCamera } from "@/features/workshop/preview/usePreviewCamera";

const PreviewScene = dynamic(
  () =>
    import("@/features/workshop/preview/PreviewScene").then((mod) => mod.PreviewScene),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-full min-h-[320px] w-full items-center justify-center bg-background">
        <div
          className="h-8 w-8 animate-pulse rounded-full bg-accent-lime/20"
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
  const { controlsRef, rotate, zoomIn, reset } = usePreviewCamera();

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
            className="relative flex min-h-[320px] flex-1 overflow-hidden"
          >
            <PreviewScene controlsRef={controlsRef} />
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
            className="absolute bottom-5 left-1/2 z-10 flex -translate-x-1/2 gap-2 rounded-full border border-border bg-surface/95 p-1.5 shadow-elevated backdrop-blur-sm"
          >
            {(
              [
                { id: "rotate", label: "Pivoter", onClick: rotate },
                { id: "zoom", label: "Zoom", onClick: zoomIn },
                { id: "reset", label: "Réinitialiser", onClick: reset },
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
