"use client";

import { HERO_TOOL_CHOICES, type ToolChoiceId } from "@/features/home/mock-data";
import { Tag } from "@/components/ui/Tag";
import { ds } from "@/lib/ds";

interface ToolTypeSelectorProps {
  selected: ToolChoiceId;
  onSelect: (id: ToolChoiceId) => void;
}

export function ToolTypeSelector({ selected, onSelect }: ToolTypeSelectorProps) {
  return (
    <div className={ds.spacing.stackSm}>
      <p className={ds.text.label}>Quel outil souhaitez-vous ?</p>
      <div className="flex flex-wrap gap-2">
        {HERO_TOOL_CHOICES.map((tool) => {
          if (!tool.available) {
            return (
              <Tag key={tool.id} comingSoon>
                {tool.label}
                <span className="ml-1.5 text-[11px] font-semibold uppercase tracking-wider text-foreground/45">
                  Bientôt
                </span>
              </Tag>
            );
          }

          return (
            <Tag
              key={tool.id}
              selected={tool.id === selected}
              onClick={() => onSelect(tool.id as ToolChoiceId)}
            >
              {tool.label}
            </Tag>
          );
        })}
      </div>
    </div>
  );
}
