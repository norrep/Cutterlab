"use client";

import { useCallback, useMemo, useState } from "react";
import { DialogueSpace } from "@/features/workshop/DialogueSpace";
import { DrawingPanel } from "@/features/workshop/DrawingPanel";
import { PreviewViewport } from "@/features/workshop/PreviewViewport";
import {
  isWorkshopUpdateActivity,
  resolvePreviewActivity,
} from "@/features/workshop/preview-activity";
import { useWorkshopDraft } from "@/features/workshop/useWorkshopDraft";
import { ContextualMeasureProvider, ContextualMeasureSizeSync } from "@/features/workshop/contextual-measure";
import { WorkshopLayout } from "@/features/workshop/WorkshopLayout";

export function WorkshopPage() {
  const workshop = useWorkshopDraft();
  const {
    draft,
    displayPreview,
    displayContourUrl,
    resolvedSourcePreviewUrl,
    replaceDrawing,
    selectTool,
    setCorrectionOpen,
    updateCleaningSettings,
    retryCleaning,
    revertCleaning,
    applyManualCrop,
    acknowledgePreviewRefined,
  } = workshop;

  const correctionActive = draft.correctionOpen && draft.analysisReady;
  const [heroReplayKey, setHeroReplayKey] = useState(0);

  const contourRefining = useMemo(
    () =>
      isWorkshopUpdateActivity(
        resolvePreviewActivity(draft.previewStale, draft.pipelineStatus),
      ),
    [draft.pipelineStatus, draft.previewStale],
  );

  const handleCloseCorrection = useCallback(() => {
    setCorrectionOpen(false);
    setHeroReplayKey((key) => key + 1);
  }, [setCorrectionOpen]);

  return (
    <ContextualMeasureProvider>
    <ContextualMeasureSizeSync sizeCm={draft.sizeCm} />
    <WorkshopLayout
      correctionOpen={correctionActive}
      drawing={
        <DrawingPanel
          analysisReady={draft.analysisReady}
          importStatus={draft.importStatus}
          importError={draft.importError}
          detectedContourUrl={displayContourUrl}
          correctionOpen={draft.correctionOpen}
          sourceType={draft.sourceType}
          sourcePreviewUrl={resolvedSourcePreviewUrl}
          cleaning={draft.cleaning}
          pipelineError={draft.pipelineError}
          contourRefining={contourRefining}
          onOpenCorrection={() => setCorrectionOpen(true)}
          onCloseCorrection={handleCloseCorrection}
          onReplaceDrawing={replaceDrawing}
          onCleaningChange={updateCleaningSettings}
          onApplyManualCrop={applyManualCrop}
          onRetryCleaning={retryCleaning}
          onRevertCleaning={revertCleaning}
        />
      }
      preview={
        <PreviewViewport
          hasDrawing={draft.hasDrawing}
          importStatus={draft.importStatus}
          pipelineStatus={draft.pipelineStatus}
          previewStale={draft.previewStale}
          importError={draft.importError}
          preview={displayPreview}
          previewRevision={draft.previewRevision}
          materialIntent={draft.materialIntent}
          toolType={draft.toolType}
          onToolSelect={selectTool}
          onPreviewRefined={acknowledgePreviewRefined}
          correctionOpen={correctionActive}
          detectedContourUrl={displayContourUrl}
          sourcePreviewUrl={resolvedSourcePreviewUrl}
          sourceType={draft.sourceType}
          contourRefining={contourRefining}
          heroReplayKey={heroReplayKey}
        />
      }
      assistant={<DialogueSpace workshop={workshop} />}
    />
    </ContextualMeasureProvider>
  );
}
