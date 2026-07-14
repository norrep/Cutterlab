import type { ReactNode } from "react";
import { WorkspaceContainer } from "@/components/layout/WorkspaceContainer";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface WorkshopLayoutProps {
  drawing: ReactNode;
  preview: ReactNode;
  assistant: ReactNode;
  /** Parenthèse correction — Espace Dialogue estompé, non interactif. */
  correctionOpen?: boolean;
}

export function WorkshopLayout({
  drawing,
  preview,
  assistant,
  correctionOpen = false,
}: WorkshopLayoutProps) {
  return (
    <WorkspaceContainer
      data-component="workshop-layout"
      data-correction-open={correctionOpen ? "true" : "false"}
      className="flex-1 py-4 md:py-6 lg:py-8"
    >
      <div
        className={cn(
          "grid items-start lg:grid-cols-[240px_minmax(0,1fr)_320px]",
          ds.spacing.gapGrid,
        )}
      >
        <div data-space="drawing" className="order-2 lg:order-1">
          {drawing}
        </div>
        <div data-space="creation" className="order-1 min-w-0 lg:order-2">
          {preview}
        </div>
        <div
          data-space="dialogue"
          className={cn(
            "order-3 lg:sticky lg:top-20 lg:self-start",
            "transition-[opacity,filter] duration-300 ease-out",
            correctionOpen && "pointer-events-none opacity-[0.28] saturate-[0.9]",
          )}
          aria-hidden={correctionOpen}
        >
          {assistant}
        </div>
      </div>
    </WorkspaceContainer>
  );
}
