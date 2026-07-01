"use client";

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

interface CreationAssistantProps {
  workshop: UseWorkshopDraftReturn;
}

export function CreationAssistant({ workshop }: CreationAssistantProps) {
  const { draft, selectTool, selectUseCase, updateDraft } = workshop;
  const dimensions = approximateDimensionsMm(draft.sizeCm);

  return (
    <aside
      data-component="creation-assistant"
      className="rounded-card border border-border bg-surface p-5 shadow-card md:p-6 lg:p-7"
    >
      <header className="mb-8 border-b border-border pb-6">
        <h2 className="text-2xl font-semibold tracking-tight text-foreground">
          Créons votre outil
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-foreground/55">
          Quelques choix simples — Cutterlab s&apos;occupe du reste.
        </p>
      </header>

      <div className="space-y-10">
        <section data-assistant-block="tool" className="space-y-4">
          <h3 className="text-sm font-semibold text-foreground">
            Quel outil souhaitez-vous fabriquer ?
          </h3>
          <div className="flex flex-wrap gap-2">
            {(
              [
                { id: "cutter" as ToolChoiceId, label: "Emporte-pièce" },
                { id: "stamp" as ToolChoiceId, label: "Tampon" },
              ] as const
            ).map((tool) => {
              const selected = draft.toolType === tool.id;
              return (
                <button
                  key={tool.id}
                  type="button"
                  data-tool-id={tool.id}
                  aria-pressed={selected}
                  onClick={() => selectTool(tool.id)}
                  className={`rounded-button border px-4 py-2.5 text-sm font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-lime ${
                    selected
                      ? "border-accent-lime bg-accent-lime/20 text-foreground shadow-card"
                      : "border-border bg-background text-foreground hover:border-accent-lime/40"
                  }`}
                >
                  {tool.label}
                </button>
              );
            })}
          </div>
        </section>

        <section data-assistant-block="size" className="space-y-4">
          <h3 className="text-sm font-semibold text-foreground">
            Quelle taille souhaitez-vous ?
          </h3>
          <RangeField
            id="workshop-size"
            value={draft.sizeCm}
            min={WORKSHOP_SIZE.min}
            max={WORKSHOP_SIZE.max}
            step={0.5}
            unit="cm"
            onChange={(sizeCm) => updateDraft({ sizeCm })}
          />
          <p className="text-xs text-foreground/50">
            Dimensions approximatives : {dimensions.width} × {dimensions.height} mm
          </p>
        </section>

        <section data-assistant-block="usage" className="space-y-4">
          <h3 className="text-sm font-semibold text-foreground">
            À quoi servira votre outil ?
          </h3>
          <div className="grid grid-cols-2 gap-2">
            {USE_CASE_OPTIONS.map((option) => {
              const selected = draft.useCase === option.id;
              return (
                <button
                  key={option.id}
                  type="button"
                  data-use-case={option.id}
                  aria-pressed={selected}
                  onClick={() => selectUseCase(option.id as UseCaseId)}
                  className={`rounded-button border px-3 py-3 text-sm font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-lime ${
                    selected
                      ? "border-accent-lime bg-accent-lime/15 text-foreground"
                      : "border-border bg-background text-foreground hover:border-accent-lime/35"
                  }`}
                >
                  {option.label}
                </button>
              );
            })}
          </div>
        </section>

        {draft.useCase ? (
          <CreationAssistantMessage useCase={draft.useCase} />
        ) : null}

        <OrderSummary draft={draft} />
      </div>
    </aside>
  );
}
