import type { ReactNode } from "react";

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
      className={`group rounded-card border border-border bg-background ${className}`}
      open={defaultOpen}
    >
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-4 text-sm font-medium text-foreground marker:content-none [&::-webkit-details-marker]:hidden">
        <span>{title}</span>
        <span
          aria-hidden
          className="text-muted transition-transform group-open:rotate-180"
        >
          ↓
        </span>
      </summary>
      {summary ? (
        <p className="border-t border-border px-5 py-3 text-sm text-foreground/60">
          {summary}
        </p>
      ) : null}
      <div className="space-y-5 border-t border-border px-5 py-5">{children}</div>
    </details>
  );
}
