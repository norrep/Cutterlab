"use client";

import type { ToolChoiceId } from "@/features/home/mock-data";
import { HERO_TOOL_CHOICES } from "@/features/home/mock-data";
import { WorkshopSection } from "@/features/workshop/WorkshopSection";

interface ToolChoiceSectionProps {
  selected: ToolChoiceId;
  disabled?: boolean;
  onSelect: (id: ToolChoiceId) => void;
}

export function ToolChoiceSection({
  selected,
  disabled = false,
  onSelect,
}: ToolChoiceSectionProps) {
  return (
    <WorkshopSection
      step={2}
      title="Type d’outil"
      description="Choisissez la forme que prendra votre dessin une fois fabriqué."
    >
      <div className="flex flex-wrap gap-2" data-component="tool-choice">
        {HERO_TOOL_CHOICES.map((tool) => {
          const isSelected = tool.available && tool.id === selected;

          if (!tool.available) {
            return (
              <span
                key={tool.id}
                data-tool-id={tool.id}
                data-tool-available="false"
                className="rounded-button border border-dashed border-border/80 bg-background/80 px-4 py-2 text-sm text-foreground/55"
              >
                {tool.label}
                <span className="ml-1.5 text-[11px] font-semibold uppercase tracking-wider text-foreground/45">
                  Bientôt
                </span>
              </span>
            );
          }

          return (
            <button
              key={tool.id}
              type="button"
              data-tool-id={tool.id}
              data-tool-available="true"
              disabled={disabled}
              onClick={() => onSelect(tool.id as ToolChoiceId)}
              aria-pressed={isSelected}
              className={`rounded-button border px-4 py-2 text-sm font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-lime disabled:cursor-not-allowed disabled:opacity-50 ${
                isSelected
                  ? "border-accent-lime bg-accent-lime/20 text-foreground shadow-card"
                  : "border-border bg-surface text-foreground hover:border-accent-lime/40"
              }`}
            >
              {tool.label}
            </button>
          );
        })}
      </div>
    </WorkshopSection>
  );
}
