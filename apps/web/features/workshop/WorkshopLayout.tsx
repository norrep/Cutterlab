"use client";

import type { ReactNode } from "react";

interface WorkshopLayoutProps {
  preview: ReactNode;
  panel: ReactNode;
}

export function WorkshopLayout({ preview, panel }: WorkshopLayoutProps) {
  return (
    <div className="mx-auto w-full max-w-7xl px-6 py-8 md:px-10 md:py-10 lg:py-12">
      <header className="mb-8 max-w-2xl md:mb-10">
        <h1 className="text-3xl font-semibold tracking-tight text-foreground md:text-4xl">
          Atelier
        </h1>
        <p className="mt-3 text-base leading-relaxed text-foreground/60 md:text-lg">
          L&apos;aperçu à gauche, vos réglages à droite — simple et rassurant.
        </p>
      </header>

      <div
        data-component="workshop-layout"
        className="grid items-start gap-8 lg:grid-cols-12 lg:gap-10 xl:gap-12"
      >
        <div className="lg:col-span-7 xl:col-span-8 lg:sticky lg:top-24 lg:self-start">
          {preview}
        </div>
        <div className="lg:col-span-5 xl:col-span-4">{panel}</div>
      </div>
    </div>
  );
}
