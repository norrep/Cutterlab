"use client";

import { Tag } from "@/components/ui/Tag";
import { PanelTitle } from "@/components/ui/Typography";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { RangeField } from "@/components/ui/RangeField";
import type { ToolChoiceId } from "@/features/home/mock-data";
import { CreationAssistantMessage } from "@/features/workshop/CreationAssistantMessage";
import { OrderSummary } from "@/features/workshop/OrderSummary";
import type { UseWorkshopDraftReturn } from "@/features/workshop/useWorkshopDraft";
import {
  approximateDimensionsMm,
  USE_CASE_OPTIONS,
  WORKSHOP_SIZE,
  type UseCaseId,
} from "@/features/workshop/workshop-types";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface CreationAssistantProps {
  workshop: UseWorkshopDraftReturn;
}

export function CreationAssistant({ workshop }: CreationAssistantProps) {
  const { draft, selectTool, selectUseCase, updateDraft } = workshop;
  const dimensions = approximateDimensionsMm(draft.sizeCm);

  return (
    <SurfaceCard
      data-component="creation-assistant"
      padding="lg"
      className={ds.spacing.stackXl}
    >
      <header className="border-b border-border pb-6">
        <PanelTitle>Créons votre outil</PanelTitle>
        <div className={cn("mt-2 space-y-1", ds.text.body)}>
          <p>Nous avons analysé votre dessin.</p>
          <p>Quelques choix simples et nous nous occupons du reste.</p>
        </div>
      </header>

      <div className={ds.spacing.stackXl}>
        <section data-assistant-block="tool" className={ds.spacing.stackSm}>
          <h3 className={ds.text.label}>Quel outil souhaitez-vous fabriquer ?</h3>
          <div className="flex flex-wrap gap-2">
            {(
              [
                { id: "cutter" as ToolChoiceId, label: "Emporte-pièce" },
                { id: "stamp" as ToolChoiceId, label: "Tampon" },
              ] as const
            ).map((tool) => (
              <Tag
                key={tool.id}
                data-tool-id={tool.id}
                selected={draft.toolType === tool.id}
                onClick={() => selectTool(tool.id)}
              >
                {tool.label}
              </Tag>
            ))}
          </div>
        </section>

        <section data-assistant-block="size" className={ds.spacing.stackSm}>
          <h3 className={ds.text.label}>Quelle taille souhaitez-vous ?</h3>
          <RangeField
            id="workshop-size"
            value={draft.sizeCm}
            min={WORKSHOP_SIZE.min}
            max={WORKSHOP_SIZE.max}
            step={0.5}
            unit="cm"
            onChange={(sizeCm) => updateDraft({ sizeCm })}
          />
          <p className={ds.text.caption}>
            Dimensions approximatives : {dimensions.width} × {dimensions.height} mm
          </p>
        </section>

        <section data-assistant-block="usage" className={ds.spacing.stackSm}>
          <h3 className={ds.text.label}>À quoi servira votre outil ?</h3>
          <div className="grid grid-cols-2 gap-2">
            {USE_CASE_OPTIONS.map((option) => (
              <Tag
                key={option.id}
                data-use-case={option.id}
                selected={draft.useCase === option.id}
                onClick={() => selectUseCase(option.id as UseCaseId)}
                className="px-3 py-3"
              >
                {option.label}
              </Tag>
            ))}
          </div>
        </section>

        <OrderSummary draft={draft} />

        {draft.useCase ? (
          <CreationAssistantMessage useCase={draft.useCase} />
        ) : null}
      </div>
    </SurfaceCard>
  );
}
