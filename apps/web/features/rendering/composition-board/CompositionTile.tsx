"use client";

import { cn } from "@/lib/cn";
import { ProductViewer } from "@/features/product-viewer";
import { ViewerErrorBoundary } from "@/features/product-viewer/ViewerErrorBoundary";
import type { CompositionBoardPreset } from "@/features/rendering/composition-board/composition-board-presets";
import { mergeCameraHints } from "@/features/rendering/composition-board/composition-board-presets";
import { WORKSHOP_SAMPLE_PREVIEW } from "@/features/workshop/workshop-preview-fixture";
import { VIEWER_SURFACE_GRADIENT } from "@/features/product-viewer/config/viewer-config";

interface CompositionTileProps {
  preset: CompositionBoardPreset;
  blind?: boolean;
}

/** Miniature statique — une intention photographique. */
export function CompositionTile({ preset, blind = false }: CompositionTileProps) {
  const cameraHints = mergeCameraHints(WORKSHOP_SAMPLE_PREVIEW.cameraHints, preset.hints);

  return (
    <figure
      data-composition-tile={preset.id}
      className="flex flex-col gap-2"
    >
      <div
        className="relative aspect-[5/4] overflow-hidden rounded-lg border border-border/40"
        style={{ background: VIEWER_SURFACE_GRADIENT }}
      >
        <ViewerErrorBoundary
          fallback={
            <div className="flex h-full items-center justify-center text-xs text-foreground/40">
              Rendu indisponible
            </div>
          }
        >
          <ProductViewer
            preview={{
              ...WORKSHOP_SAMPLE_PREVIEW,
              fixtureId: `composition-${preset.id}`,
              cameraHints,
            }}
            variant="static-board"
            className="h-full"
          />
        </ViewerErrorBoundary>
        {!blind ? (
          <span
            className={cn(
              "pointer-events-none absolute left-2 top-2 rounded-md px-2 py-0.5",
              "bg-background/80 text-sm font-semibold tabular-nums text-foreground",
            )}
          >
            {preset.id}
          </span>
        ) : (
          <span
            className={cn(
              "pointer-events-none absolute left-2 top-2 rounded-md px-2 py-0.5",
              "bg-background/80 text-sm font-semibold text-foreground/70",
            )}
          >
            ?
          </span>
        )}
      </div>
      {!blind ? (
        <figcaption className="space-y-0.5 px-0.5">
          <p className="text-sm font-medium text-foreground">
            {preset.id} — {preset.label}
          </p>
          <p className="text-xs leading-relaxed text-foreground/55">{preset.vision}</p>
        </figcaption>
      ) : null}
    </figure>
  );
}
