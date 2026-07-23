"use client";

import { useCallback, useMemo, useState } from "react";
import { ImportCropStep } from "@/features/import/ImportCropStep";
import { ImportVerifyDrawingStep } from "@/features/import/ImportVerifyDrawingStep";
import {
  isImportAnalyzing,
  shouldShowImportCropStep,
  shouldShowImportVerifyStep,
} from "@/features/import/resolve-import-pipeline";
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
    isContourBusy,
    applyManualCrop,
    applyTopologyChoices,
    openCropAdjustFromCorrection,
    closeCropAdjust,
    acknowledgePreviewRefined,
  } = workshop;

  const importCropActive = shouldShowImportCropStep(draft);
  const importVerifyActive = shouldShowImportVerifyStep(draft);
  const cropAdjustActive = draft.cropAdjustOpen && draft.sourceType === "image";
  const cropStepActive = importCropActive || cropAdjustActive;
  const analyzing = isImportAnalyzing(draft.importStatus);
  const awaitingImportValidation = importCropActive || importVerifyActive;
  const processingWithoutPreview =
    draft.hasDrawing &&
    !displayPreview &&
    (draft.pipelineStatus === "cleaning" ||
      draft.pipelineStatus === "waitingForPreview" ||
      draft.pipelineStatus === "generatingPreview");
  const [heroReplayKey, setHeroReplayKey] = useState(0);

  const correctionActive = draft.correctionOpen && draft.analysisReady;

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
    {cropStepActive && resolvedSourcePreviewUrl ? (
      <ImportCropStep
        imageUrl={resolvedSourcePreviewUrl}
        initialCrop={draft.cleaning.manualCrop}
        applying={isContourBusy}
        onValidate={applyManualCrop}
        onCancel={cropAdjustActive ? closeCropAdjust : undefined}
      />
    ) : null}
    {importVerifyActive && draft.topologyDecision ? (
      <ImportVerifyDrawingStep
        topology={draft.topologyDecision}
        previewUrl={resolvedSourcePreviewUrl}
        sourceImageUrl={resolvedSourcePreviewUrl}
        initialCrop={draft.cleaning.manualCrop}
        applying={isContourBusy}
        errorMessage={draft.importError}
        onConfirm={(result) => {
          void applyTopologyChoices(result);
        }}
      />
    ) : null}
    <WorkshopLayout
      correctionOpen={correctionActive}
      drawing={
        <DrawingPanel
          analysisReady={draft.analysisReady}
          importStatus={draft.importStatus}
          importError={draft.importError}
          detectedContourUrl={displayContourUrl}
          correctionOpen={draft.correctionOpen}
          importStep={draft.importStep}
          importDetection={draft.importDetection}
          sourceType={draft.sourceType}
          sourcePreviewUrl={resolvedSourcePreviewUrl}
          cleaning={draft.cleaning}
          pipelineError={draft.pipelineError}
          contourRefining={contourRefining}
          onOpenCorrection={() => setCorrectionOpen(true)}
          onCloseCorrection={handleCloseCorrection}
          onOpenCropAdjust={openCropAdjustFromCorrection}
          onReplaceDrawing={replaceDrawing}
          onCleaningChange={updateCleaningSettings}
          onRetryCleaning={retryCleaning}
          onRevertCleaning={revertCleaning}
        />
      }
      preview={
        awaitingImportValidation || analyzing ? (
          <div
            data-component="preview-awaiting-validation"
            className="flex min-h-[min(52vh,520px)] flex-1 flex-col items-center justify-center gap-3 rounded-card border border-border bg-gradient-to-br from-cream to-clay px-8 text-center md:min-h-[min(56vh,560px)]"
          >
            <div
              className={`h-10 w-10 rounded-full border border-accent-lime/30 bg-accent-lime/10 ${analyzing ? "animate-pulse" : ""}`}
              aria-hidden
            />
            <p className="text-sm font-medium text-foreground/75">
              {analyzing
                ? "Analyse du dessin…"
                : importVerifyActive
                  ? "Vérifiez votre dessin"
                  : "Vérifiez le dessin détecté"}
            </p>
            {!analyzing ? (
              <p className="max-w-sm text-xs text-foreground/50">
                {importVerifyActive
                  ? "Confirmez les parties à conserver — la preview 3D apparaîtra ensuite."
                  : "Ajustez le cadrage si besoin, puis continuez — la preview 3D apparaîtra ensuite."}
              </p>
            ) : null}
          </div>
        ) : (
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
          processingWithoutPreview={processingWithoutPreview}
        />
        )
      }
      assistant={<DialogueSpace workshop={workshop} />}
    />
    </ContextualMeasureProvider>
  );
}
