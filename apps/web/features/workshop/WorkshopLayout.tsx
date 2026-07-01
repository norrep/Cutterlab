import type { ReactNode } from "react";

interface WorkshopLayoutProps {
  drawing: ReactNode;
  preview: ReactNode;
  assistant: ReactNode;
}

export function WorkshopLayout({ drawing, preview, assistant }: WorkshopLayoutProps) {
  return (
    <div
      data-component="workshop-layout"
      className="mx-auto w-full max-w-[1600px] flex-1 px-4 py-6 md:px-8 md:py-8 lg:py-10"
    >
      <div className="grid items-start gap-6 lg:grid-cols-[240px_minmax(0,1fr)_320px] lg:gap-8 xl:grid-cols-[260px_minmax(0,1fr)_360px] xl:gap-10">
        <div className="order-2 lg:order-1">{drawing}</div>
        <div className="order-1 lg:order-2">{preview}</div>
        <div className="order-3 lg:sticky lg:top-24 lg:self-start">{assistant}</div>
      </div>
    </div>
  );
}
