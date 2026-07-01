import type { ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface CollapsibleSectionProps {
  title: string;
  summary?: string;
  children: ReactNode;
  defaultOpen?: boolean;
  className?: string;
}

export function CollapsibleSection({
  title,
  summary,
  children,
  defaultOpen = false,
  className = "",
}: CollapsibleSectionProps) {
  return (
    <details
      data-component="collapsible-section"
      className={cn("group", ds.card.inset, ds.transition, className)}
      open={defaultOpen}
    >
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-4 text-sm font-medium text-foreground marker:content-none [&::-webkit-details-marker]:hidden">
        <span>{title}</span>
        <span
          aria-hidden
          className={cn("text-muted", ds.transition, "group-open:rotate-180")}
        >
          ↓
        </span>
      </summary>
      {summary ? (
        <p className={cn("border-t border-border px-5 py-3", ds.text.body)}>{summary}</p>
      ) : null}
      <div className="space-y-5 border-t border-border px-5 py-5">{children}</div>
    </details>
  );
}
