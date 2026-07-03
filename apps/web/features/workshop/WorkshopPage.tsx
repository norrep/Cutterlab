"use client";

import { CreationAssistant } from "@/features/workshop/CreationAssistant";
import { DrawingPanel } from "@/features/workshop/DrawingPanel";
import { PreviewViewport } from "@/features/workshop/PreviewViewport";
import { useWorkshopDraft } from "@/features/workshop/useWorkshopDraft";
import { WorkshopLayout } from "@/features/workshop/WorkshopLayout";

export function WorkshopPage() {
  const workshop = useWorkshopDraft();
  const { draft, replaceDrawing } = workshop;

  return (
    <WorkshopLayout
      drawing={
        <DrawingPanel
          drawingLabel={draft.drawingLabel}
          analysisReady={draft.analysisReady}
          onReplaceDrawing={() => replaceDrawing()}
        />
      }
      preview={<PreviewViewport hasDrawing={draft.hasDrawing} useCase={draft.useCase} />}
      assistant={<CreationAssistant workshop={workshop} />}
    />
  );
}
