"use client";

import { useEffect, useState } from "react";
import { CreationPanel } from "@/features/workshop/CreationPanel";
import { PreviewStage } from "@/features/workshop/PreviewStage";
import { useWorkshopDraft } from "@/features/workshop/useWorkshopDraft";
import { WorkshopLayout } from "@/features/workshop/WorkshopLayout";
import { resolvePreviewStage } from "@/features/workshop/workshop-types";

export function WorkshopPage() {
  const workshop = useWorkshopDraft();
  const { draft, setPreviewStage, prepareOrder } = workshop;
  const [orderPrepared, setOrderPrepared] = useState(false);
  const activePreview = resolvePreviewStage(draft);

  useEffect(() => {
    if (!draft.hasDrawing) setOrderPrepared(false);
  }, [draft.hasDrawing]);

  function handlePrepareOrder() {
    prepareOrder();
    setOrderPrepared(true);
  }

  return (
    <WorkshopLayout
      preview={
        <PreviewStage
          activeStage={activePreview}
          hasDrawing={draft.hasDrawing}
          onStageSelect={setPreviewStage}
        />
      }
      panel={
        <CreationPanel
          workshop={{
            ...workshop,
            prepareOrder: handlePrepareOrder,
          }}
          orderPrepared={orderPrepared}
        />
      }
    />
  );
}
