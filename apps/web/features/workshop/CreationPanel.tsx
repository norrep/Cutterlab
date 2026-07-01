"use client";

import type { UseWorkshopDraftReturn } from "@/features/workshop/useWorkshopDraft";
import { DrawingImportSection } from "@/features/workshop/DrawingImportSection";
import { OrderSummary } from "@/features/workshop/OrderSummary";
import { ToolChoiceSection } from "@/features/workshop/ToolChoiceSection";
import { ToolParamsSection } from "@/features/workshop/ToolParamsSection";
import { resolvePreviewStage } from "@/features/workshop/workshop-types";

interface CreationPanelProps {
  workshop: UseWorkshopDraftReturn;
  orderPrepared?: boolean;
}

export function CreationPanel({ workshop, orderPrepared = false }: CreationPanelProps) {
  const { draft, importDrawing, replaceDrawing, selectTool, updateDraft, prepareOrder } =
    workshop;

  const configDisabled = !draft.hasDrawing;
  const activePreview = resolvePreviewStage(draft);

  return (
    <aside
      data-component="creation-panel"
      className="rounded-card border border-border bg-surface p-5 shadow-card md:p-6 lg:p-7"
    >
      <header className="mb-8 space-y-2 border-b border-border pb-6">
        <p className="text-xs font-semibold uppercase tracking-wider text-foreground/50">
          Atelier
        </p>
        <h2 className="text-2xl font-semibold tracking-tight text-foreground">
          Créons votre outil
        </h2>
        <p className="text-sm leading-relaxed text-foreground/55">
          Importez, choisissez, ajustez — sans connaissance 3D.
        </p>
      </header>

      <div className="space-y-10">
        <DrawingImportSection
          hasDrawing={draft.hasDrawing}
          drawingLabel={draft.drawingLabel}
          onImport={() => importDrawing("Mon dessin")}
          onReplace={replaceDrawing}
        />

        <ToolChoiceSection
          selected={draft.toolType}
          disabled={configDisabled}
          onSelect={selectTool}
        />

        <ToolParamsSection
          toolType={draft.toolType}
          sizeCm={draft.sizeCm}
          depthMm={draft.depthMm}
          solidity={draft.solidity}
          detailLevel={draft.detailLevel}
          brandMark={draft.brandMark}
          advanced={draft.advanced}
          disabled={configDisabled}
          onSizeChange={(sizeCm) => updateDraft({ sizeCm })}
          onDepthChange={(depthMm) => updateDraft({ depthMm })}
          onSolidityChange={(solidity) => updateDraft({ solidity })}
          onDetailChange={(detailLevel) => updateDraft({ detailLevel })}
          onBrandMarkChange={(brandMark) => updateDraft({ brandMark })}
          onAdvancedChange={(patch) =>
            updateDraft({ advanced: { ...draft.advanced, ...patch } })
          }
        />

        <OrderSummary
          draft={draft}
          orderPrepared={orderPrepared}
          onPrepareOrder={prepareOrder}
        />
      </div>

      <p
        data-analysis-status={activePreview !== "idle" ? "ready" : "waiting"}
        className="sr-only"
      >
        {draft.hasDrawing
          ? "Analyse du dessin terminée — preview disponible."
          : "En attente d’un dessin."}
      </p>
    </aside>
  );
}
