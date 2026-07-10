"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Tag } from "@/components/ui/Tag";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { RangeField } from "@/components/ui/RangeField";
import { BladePositionField } from "@/features/workshop/BladePositionField";
import { CutterlabCompanion, useCutterlabCompanion } from "@/features/workshop/cutterlab-companion";
import { resolveCompanionPhase } from "@/features/workshop/cutterlab-companion/companion-phase";
import { OrderSummary } from "@/features/workshop/OrderSummary";
import type { UseWorkshopDraftReturn } from "@/features/workshop/useWorkshopDraft";
import {
  formatSizeCmDisplay,
  formatWorkshopDimensionsLabel,
  MATERIAL_INTENT_OPTIONS,
  maxDimensionMmFromSizeCm,
  workshopSizeBoundsForTool,
  type MaterialIntentId,
} from "@/features/workshop/workshop-types";
import {
  useContextualMeasurePinned,
  useContextualMeasureTriggers,
} from "@/features/workshop/contextual-measure";
import { ds } from "@/lib/ds";

interface DialogueSpaceProps {
  workshop: UseWorkshopDraftReturn;
}

export function DialogueSpace({ workshop }: DialogueSpaceProps) {
  const {
    draft,
    selectMaterialIntent,
    selectSizeCm,
    updateCleaningSettings,
    isGenerateBusy,
    isContourBusy,
  } = workshop;

  const [materialEngaged, setMaterialEngaged] = useState(false);
  const measurePinned = useContextualMeasurePinned();
  const { beginSizeAdjust, pulseSizeAdjust, endSizeAdjust, setMeasurePinned } =
    useContextualMeasureTriggers();

  useEffect(() => {
    setMaterialEngaged(false);
  }, [draft.toolType]);

  const hasPreview = Boolean(draft.preview ?? draft.lastValidPreview);
  const companionPhase = resolveCompanionPhase({
    hasDrawing: draft.hasDrawing,
    importStatus: draft.importStatus,
    pipelineStatus: draft.pipelineStatus,
    previewStale: draft.previewStale,
    hasPreview,
    isGenerateBusy,
    isContourBusy,
    materialEngaged,
  });

  const companionView = useCutterlabCompanion({
    materialIntent: draft.materialIntent,
    sizeCm: draft.sizeCm,
    toolType: draft.toolType,
    cleaning: draft.cleaning,
    preview: draft.preview ?? draft.lastValidPreview,
    previewRevision: draft.previewRevision,
  });

  const handleMaterialSelect = useCallback(
    (materialIntent: MaterialIntentId) => {
      setMaterialEngaged(true);
      selectMaterialIntent(materialIntent);
    },
    [selectMaterialIntent],
  );

  const aspectRatio = useMemo(() => {
    const preview = draft.preview ?? draft.lastValidPreview;
    if (preview?.workshopSize?.aspectRatio) return preview.workshopSize.aspectRatio;
    return draft.aspectRatio > 0 ? draft.aspectRatio : 1;
  }, [draft.aspectRatio, draft.lastValidPreview, draft.preview]);

  const maxDimensionMm = useMemo(
    () => maxDimensionMmFromSizeCm(draft.sizeCm),
    [draft.sizeCm],
  );

  const sizeBounds = useMemo(
    () => workshopSizeBoundsForTool(draft.toolType),
    [draft.toolType],
  );

  const sizeCmLabel = useMemo(
    () => formatSizeCmDisplay(draft.sizeCm),
    [draft.sizeCm],
  );

  const toolDimensionsLabel = useMemo(() => {
    const preview = draft.preview ?? draft.lastValidPreview;
    return formatWorkshopDimensionsLabel({
      workshopSize: preview?.workshopSize,
      maxDimensionMm,
      aspectRatio,
    });
  }, [aspectRatio, draft.lastValidPreview, draft.preview, maxDimensionMm]);

  return (
    <SurfaceCard
      data-component="dialogue-space"
      data-space="dialogue"
      padding="md"
      className={ds.spacing.stackSm}
    >
      <CutterlabCompanion
        view={companionView}
        phase={companionPhase}
        decisions={{
          toolType: draft.toolType,
          materialIntent: draft.materialIntent,
          contourFidelity: draft.cleaning.contourFidelity,
        }}
      />

      <section
        data-assistant-block="material"
        data-material-tasks-future="enabled"
        className={ds.spacing.stackSm}
      >
        <h3 className={ds.text.label}>Que souhaitez-vous découper ?</h3>
        <div className="grid grid-cols-2 gap-1.5">
          {MATERIAL_INTENT_OPTIONS.map((option) => (
            <Tag
              key={option.id}
              data-material-intent={option.id}
              selected={draft.materialIntent === option.id}
              onClick={() => handleMaterialSelect(option.id as MaterialIntentId)}
              className="h-auto px-2.5 py-2 text-left"
            >
              <span className="block text-sm font-medium">
                <span aria-hidden>{option.emoji} </span>
                {option.label}
              </span>
            </Tag>
          ))}
        </div>
      </section>

      <section data-assistant-block="size" className="space-y-2">
        <div className="flex items-baseline justify-between gap-3">
          <h3 className={ds.text.label}>Taille</h3>
          <span className="text-sm font-semibold tabular-nums text-foreground/85">
            {sizeCmLabel}
          </span>
        </div>
        <p className="text-xs tabular-nums text-foreground/55">{toolDimensionsLabel}</p>
        <RangeField
          id="workshop-size"
          value={draft.sizeCm}
          min={sizeBounds.minCm}
          max={sizeBounds.maxCm}
          step={0.5}
          hideValue
          onAdjustStart={beginSizeAdjust}
          onAdjust={pulseSizeAdjust}
          onAdjustEnd={endSizeAdjust}
          onChange={selectSizeCm}
        />
        <label className="flex cursor-pointer items-center gap-2 text-sm text-foreground/70">
          <input
            type="checkbox"
            checked={measurePinned}
            onChange={(event) => setMeasurePinned(event.target.checked)}
            className="h-4 w-4 rounded border-border accent-accent-lime"
          />
          Voir la taille sur l&apos;aperçu
        </label>
      </section>

      <BladePositionField
        cleaning={draft.cleaning}
        onCleaningChange={updateCleaningSettings}
      />

      <OrderSummary />
    </SurfaceCard>
  );
}

/** @deprecated — préférer DialogueSpace */
export const CreationAssistant = DialogueSpace;
