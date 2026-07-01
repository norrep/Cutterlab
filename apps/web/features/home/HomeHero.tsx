"use client";

import { useState } from "react";
import { DemoPipeline } from "@/features/home/DemoPipeline";
import { HeroImport } from "@/features/home/HeroImport";
import type { ToolChoiceId } from "@/features/home/mock-data";
import { ToolTypeSelector } from "@/features/home/ToolTypeSelector";
import { TrustLine } from "@/features/home/TrustLine";

export function HomeHero() {
  const [selectedTool, setSelectedTool] = useState<ToolChoiceId>("cutter");

  return (
    <section
      data-component="home-hero"
      className="flex min-h-[calc(100svh-4rem)] flex-col justify-center py-12 md:py-16 lg:py-20"
    >
      <div className="mx-auto w-full max-w-7xl px-6 md:px-10">
        <div className="grid items-start gap-12 lg:grid-cols-12 lg:gap-16 xl:gap-20">
          <div className="flex flex-col gap-10 lg:col-span-7 lg:gap-12">
            <div className="max-w-xl">
              <h1 className="text-4xl font-semibold leading-[1.1] tracking-tight text-foreground md:text-5xl lg:text-[3.25rem]">
                Vos dessins.
                <br />
                Nos outils.
              </h1>
              <p className="mt-5 text-lg leading-relaxed text-muted md:mt-6">
                Transformez un dessin ou une photo en outil personnalisé en
                quelques secondes.
              </p>
            </div>

            <div data-hero-primary className="w-full">
              <HeroImport />
            </div>

            <div className="flex flex-col gap-8 border-t border-border/60 pt-10">
              <ToolTypeSelector
                selected={selectedTool}
                onSelect={setSelectedTool}
              />
              <TrustLine />
            </div>
          </div>

          <div className="lg:col-span-5 lg:sticky lg:top-24 lg:self-start">
            <DemoPipeline />
          </div>
        </div>
      </div>
    </section>
  );
}
