"use client";

import {
  MockContourVisual,
  MockDrawingVisual,
  MockTool3dVisual,
} from "@/features/home/demo-pipeline-media";
import { BrandSignature } from "@/components/visuals/BrandSignature";
import type { PreviewStageId } from "@/features/workshop/workshop-types";

const STAGES: { id: PreviewStageId; label: string }[] = [
  { id: "drawing", label: "Dessin" },
  { id: "contour", label: "Contour" },
  { id: "preview3d", label: "Outil 3D" },
  { id: "final", label: "Rendu" },
];

interface PreviewStageProps {
  activeStage: PreviewStageId;
  hasDrawing: boolean;
  onStageSelect: (stage: PreviewStageId) => void;
}

function PreviewMedia({ stage }: { stage: PreviewStageId }) {
  if (stage === "idle") {
    return (
      <div
        data-preview-placeholder
        className="flex h-full min-h-[280px] flex-col items-center justify-center gap-4 px-8 text-center md:min-h-[420px]"
      >
        <span className="flex h-14 w-14 items-center justify-center rounded-full border border-dashed border-accent-lime/40 bg-accent-lime/10 text-xl text-foreground/70">
          ◻
        </span>
        <div className="max-w-sm space-y-2">
          <p className="text-base font-medium text-foreground">
            Votre outil apparaîtra ici
          </p>
          <p className="text-sm leading-relaxed text-foreground/55">
            Importez un dessin à droite pour voir le contour détecté, puis la
            preview 3D.
          </p>
        </div>
      </div>
    );
  }

  if (stage === "drawing") {
    return (
      <div data-preview-live="drawing" className="h-full min-h-[280px] md:min-h-[420px]">
        <MockDrawingVisual />
      </div>
    );
  }

  if (stage === "contour") {
    return (
      <div data-preview-live="contour" className="h-full min-h-[280px] md:min-h-[420px]">
        <MockContourVisual />
      </div>
    );
  }

  if (stage === "preview3d" || stage === "final") {
    return (
      <div
        data-preview-live={stage}
        className="relative h-full min-h-[280px] md:min-h-[420px]"
      >
        <MockTool3dVisual />
        {stage === "final" ? (
          <div className="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-background/80 to-transparent px-6 py-5">
            <BrandSignature className="text-foreground/60" />
          </div>
        ) : null}
      </div>
    );
  }

  return null;
}

function maxStageIndex(stage: PreviewStageId): number {
  const order: PreviewStageId[] = ["drawing", "contour", "preview3d", "final"];
  if (stage === "idle") return -1;
  return order.indexOf(stage);
}

function isStageEnabled(stage: PreviewStageId, activeStage: PreviewStageId) {
  return maxStageIndex(stage) <= maxStageIndex(activeStage);
}

export function PreviewStage({ activeStage, hasDrawing, onStageSelect }: PreviewStageProps) {
  const displayStage = activeStage === "idle" ? "idle" : activeStage;

  return (
    <div
      data-component="preview-stage"
      className="flex flex-col overflow-hidden rounded-card border border-border bg-surface shadow-card"
    >
      <div className="border-b border-border px-5 py-4 md:px-6">
        <p className="text-xs font-semibold uppercase tracking-wider text-foreground/50">
          Aperçu
        </p>
        <h2 className="mt-1 text-lg font-semibold text-foreground md:text-xl">
          {displayStage === "idle"
            ? "En attente de votre dessin"
            : STAGES.find((s) => s.id === displayStage)?.label ?? "Preview"}
        </h2>
      </div>

      <div className="relative flex-1 bg-background">
        <PreviewMedia stage={displayStage} />
      </div>

      {hasDrawing ? (
        <div
          data-preview-tabs
          className="grid grid-cols-4 gap-1 border-t border-border bg-surface p-2"
          role="tablist"
          aria-label="Étapes de preview"
        >
          {STAGES.map((stage) => {
            const enabled = hasDrawing && isStageEnabled(stage.id, activeStage);
            const selected = displayStage === stage.id;

            return (
              <button
                key={stage.id}
                type="button"
                role="tab"
                aria-selected={selected}
                disabled={!enabled}
                data-preview-tab={stage.id}
                onClick={() => enabled && onStageSelect(stage.id)}
                className={`rounded-button px-2 py-2.5 text-xs font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-lime md:text-sm ${
                  selected
                    ? "bg-accent-lime/20 text-foreground"
                    : enabled
                      ? "text-foreground/70 hover:bg-background"
                      : "cursor-not-allowed text-foreground/30"
                }`}
              >
                {stage.label}
              </button>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}
