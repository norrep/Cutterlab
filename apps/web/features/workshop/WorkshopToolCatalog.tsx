"use client";

import { Tag } from "@/components/ui/Tag";
import type { ToolChoiceId } from "@/features/home/mock-data";
import {
  availableWorkshopTools,
  hasUpcomingWorkshopTools,
  type WorkshopToolDefinition,
} from "@/features/workshop/workshop-tool-catalog";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface WorkshopToolCatalogProps {
  selected: ToolChoiceId;
  onSelect: (toolType: ToolChoiceId) => void;
  className?: string;
}

function CompactToolChip({
  tool,
  selected,
  onSelect,
}: {
  tool: WorkshopToolDefinition;
  selected: ToolChoiceId;
  onSelect: (toolType: ToolChoiceId) => void;
}) {
  const isSelected = tool.id === selected;

  return (
    <Tag
      data-tool-id={tool.id}
      data-tool-status={tool.status}
      selected={isSelected}
      onClick={() => onSelect(tool.id as ToolChoiceId)}
      className="shrink-0 whitespace-nowrap px-3 py-2 text-sm"
    >
      <span aria-hidden className="mr-1">
        {tool.icon}
      </span>
      {tool.label}
    </Tag>
  );
}

export function WorkshopToolCatalog({ selected, onSelect, className }: WorkshopToolCatalogProps) {
  const tools = availableWorkshopTools();
  const showUpcomingHint = hasUpcomingWorkshopTools();

  return (
    <section
      data-component="workshop-tool-catalog"
      data-space="creation-tool"
      data-catalog-display="compact"
      className={cn("min-w-0", className)}
    >
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <span className={cn(ds.text.caption, "shrink-0 text-foreground/45")}>
          Que fabriquez-vous ?
        </span>

        <div className="-mx-0.5 flex min-w-0 flex-1 items-center gap-2 overflow-x-auto px-0.5 pb-0.5 [scrollbar-width:thin]">
          {tools.map((tool) => (
            <CompactToolChip
              key={tool.id}
              tool={tool}
              selected={selected}
              onSelect={onSelect}
            />
          ))}
        </div>

        {showUpcomingHint ? (
          <button
            type="button"
            disabled
            title="Bientôt disponible"
            className="shrink-0 text-[11px] text-foreground/35"
          >
            D&apos;autres outils arrivent bientôt.
          </button>
        ) : null}
      </div>
    </section>
  );
}
