import type { ReactNode } from "react";
import { Container } from "@/components/ui/Container";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface WorkshopLayoutProps {
  drawing: ReactNode;
  preview: ReactNode;
  assistant: ReactNode;
}

export function WorkshopLayout({ drawing, preview, assistant }: WorkshopLayoutProps) {
  return (
    <Container
      width="wide"
      data-component="workshop-layout"
      className="flex-1 py-6 md:py-8 lg:py-10"
    >
      <div
        className={cn(
          "grid items-start lg:grid-cols-[240px_minmax(0,1fr)_320px]",
          ds.spacing.gapGrid,
          "xl:grid-cols-[260px_minmax(0,1fr)_360px]",
        )}
      >
        <div className="order-2 lg:order-1">{drawing}</div>
        <div className="order-1 lg:order-2">{preview}</div>
        <div className="order-3 lg:sticky lg:top-24 lg:self-start">{assistant}</div>
      </div>
    </Container>
  );
}
