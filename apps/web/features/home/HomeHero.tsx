"use client";

import { useState } from "react";
import { DemoPipeline } from "@/features/home/DemoPipeline";
import { HeroAnnotations } from "@/features/home/HeroAnnotations";
import { HeroImport } from "@/features/home/HeroImport";
import type { ToolChoiceId } from "@/features/home/mock-data";
import { ToolTypeSelector } from "@/features/home/ToolTypeSelector";
import { TrustLine } from "@/features/home/TrustLine";
import { cn } from "@/lib/cn";

export function HomeHero() {
  const [selectedTool, setSelectedTool] = useState<ToolChoiceId>("cutter");

  return (
    <section
      data-component="home-hero"
      className="relative flex min-h-[calc(100svh-4rem)] flex-col justify-center overflow-hidden py-14 md:py-20 lg:py-24"
    >
      <div
        className="pointer-events-none absolute inset-0"
        aria-hidden
        style={{
          backgroundImage:
            "radial-gradient(ellipse 80% 60% at 20% 20%, rgba(245,240,232,0.9) 0%, transparent 55%), radial-gradient(ellipse 70% 50% at 85% 75%, rgba(237,230,220,0.45) 0%, transparent 50%), linear-gradient(180deg, var(--cl-background) 0%, #FAFAF8 100%)",
        }}
      />
      <HeroAnnotations />

      <div className="relative mx-auto w-full max-w-7xl px-6 md:px-10">
        <div className="grid items-start gap-12 lg:grid-cols-12 lg:gap-16 xl:gap-20">
          <div className="flex flex-col gap-10 lg:col-span-7 lg:gap-12">
            <div className="relative max-w-xl">
              <p
                className="mb-4 inline-block rotate-[-2deg] text-sm text-foreground/50"
                style={{ fontFamily: "'Segoe Print', 'Bradley Hand', 'Comic Sans MS', cursive" }}
              >
                Bienvenue dans l&apos;atelier Cutterlab
              </p>
              <h1 className="text-4xl font-semibold leading-[1.08] tracking-tight text-foreground md:text-5xl lg:text-[3.25rem]">
                Vos dessins.
                <br />
                Nos outils.
              </h1>
              <p className="mt-5 text-lg leading-relaxed text-muted md:mt-6">
                Transformez un dessin ou une photo en outil personnalisé — du
                croquis à la pièce finie, sans jargon technique.
              </p>
              <p
                className="mt-4 text-sm text-foreground/45"
                style={{ fontFamily: "'Segoe Print', 'Bradley Hand', 'Comic Sans MS', cursive" }}
              >
                → commencez par importer votre idée
              </p>
            </div>

            <div data-hero-primary className="w-full">
              <HeroImport />
            </div>

            <div className={cn("flex flex-col gap-8 border-t border-border/50 pt-10")}>
              <ToolTypeSelector selected={selectedTool} onSelect={setSelectedTool} />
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
