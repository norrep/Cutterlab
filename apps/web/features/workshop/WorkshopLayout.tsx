import type { ReactNode } from "react";
import { WorkspaceContainer } from "@/components/layout/WorkspaceContainer";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface WorkshopLayoutProps {
  drawing: ReactNode;
  preview: ReactNode;
  assistant: ReactNode;
}

export function WorkshopLayout({ drawing, preview, assistant }: WorkshopLayoutProps) {
  return (
    <WorkspaceContainer
      data-component="workshop-layout"
      className="flex-1 py-6 md:py-8 lg:py-10"
    >
      <div
        className={cn(
          "grid items-start lg:grid-cols-[260px_minmax(0,1fr)_350px]",
          ds.spacing.gapGrid,
        )}
      >
        <div className="order-2 lg:order-1">{drawing}</div>
        <div className="order-1 min-w-0 lg:order-2">{preview}</div>
        <div className="order-3 lg:sticky lg:top-24 lg:self-start">{assistant}</div>
      </div>
    </WorkspaceContainer>
  );
}
