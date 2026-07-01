"use client";

import { HERO_TOOL_CHOICES, type ToolChoiceId } from "@/features/home/mock-data";

interface ToolTypeSelectorProps {
  selected: ToolChoiceId;
  onSelect: (id: ToolChoiceId) => void;
}

export function ToolTypeSelector({ selected, onSelect }: ToolTypeSelectorProps) {
  return (
    <div className="space-y-3">
      <p className="text-sm font-medium text-foreground">Quel outil souhaitez-vous ?</p>
      <div className="flex flex-wrap gap-2">
        {HERO_TOOL_CHOICES.map((tool) => {
          const isSelected = tool.available && tool.id === selected;

          if (!tool.available) {
            return (
              <span
                key={tool.id}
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
              onClick={() => onSelect(tool.id as ToolChoiceId)}
              className={`rounded-button border px-4 py-2 text-sm font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-lime ${
                isSelected
                  ? "border-accent-lime bg-accent-lime/20 text-foreground shadow-card"
                  : "border-border bg-surface text-foreground hover:border-accent-lime/40"
              }`}
              aria-pressed={isSelected}
            >
              {tool.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
