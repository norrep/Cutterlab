"use client";

import Link from "next/link";
import { CardTitle } from "@/components/ui/Typography";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface DrawingPanelProps {
  drawingLabel: string;
  analysisReady: boolean;
  onReplaceDrawing: () => void;
}

export function DrawingPanel({
  analysisReady,
  onReplaceDrawing,
}: DrawingPanelProps) {
  return (
    <aside data-component="drawing-panel" className={cn("flex flex-col", ds.spacing.stackLg)}>
      <Link
        href="/"
        className={cn(
          "inline-flex items-center gap-2 text-sm text-foreground/60",
          ds.transition,
          "hover:text-foreground",
        )}
      >
        <span aria-hidden>←</span>
        Retour à l&apos;accueil
      </Link>

      <div className={ds.spacing.stackMd}>
        <CardTitle as="h2">Votre dessin</CardTitle>

        <div
          data-drawing-thumbnail
          className="flex aspect-[4/3] w-full items-center justify-center overflow-hidden rounded-card border border-border bg-gradient-to-br from-cream to-clay p-8"
        >
          <svg viewBox="0 0 64 64" className="h-full max-h-28 w-full max-w-28" aria-hidden>
            <path
              d="M18 46 Q32 18 46 46 Q38 40 32 46 Q26 40 18 46"
              fill="none"
              stroke="#1A1A1A"
              strokeWidth="2"
              strokeLinecap="round"
            />
          </svg>
        </div>

        {analysisReady ? (
          <SurfaceCard
            data-component="drawing-analysis"
            data-analysis-status="ready"
            className={ds.spacing.stackSm}
          >
            <p className="flex items-center gap-2 text-sm font-semibold text-foreground">
              <span className="text-accent-lime" aria-hidden>
                ✓
              </span>
              Analyse terminée
            </p>
            <p className="text-sm text-foreground/75">Votre dessin est prêt.</p>
            <div className={cn("space-y-0.5 pt-1 text-sm leading-snug text-foreground/55")}>
              <p>Besoin d&apos;un ajustement ?</p>
              <p>Corrigez le dessin.</p>
            </div>
          </SurfaceCard>
        ) : null}

        <div data-drawing-actions className="divide-y divide-border/60">
          <button
            type="button"
            data-drawing-correction
            aria-label="Corriger le dessin — recadrer, nettoyer, lisser"
            className={cn(
              "group flex w-full items-center gap-3.5 py-5 text-left",
              ds.transition,
              "hover:bg-background/50",
            )}
          >
            <span className="w-7 shrink-0 text-center text-lg leading-none opacity-85" aria-hidden>
              ✏️
            </span>
            <span className="min-w-0 flex-1 space-y-0.5">
              <span className="block text-sm font-medium text-foreground">
                Corriger le dessin
              </span>
              <span className={ds.text.caption}>Recadrer · Nettoyer · Lisser</span>
            </span>
            <span
              className={cn(
                "shrink-0 text-lg text-foreground/25",
                ds.transition,
                "group-hover:text-foreground/45",
              )}
              aria-hidden
            >
              ›
            </span>
          </button>

          <button
            type="button"
            data-drawing-replace
            onClick={onReplaceDrawing}
            className={cn(
              "group flex w-full items-center gap-3.5 py-5 text-left",
              ds.transition,
              "hover:bg-background/50",
            )}
          >
            <span className="w-7 shrink-0 text-center text-lg leading-none opacity-85" aria-hidden>
              ↺
            </span>
            <span className="min-w-0 flex-1 space-y-0.5">
              <span className="block text-sm font-medium text-foreground">
                Importer un autre dessin
              </span>
              <span className={ds.text.caption}>Choisir un nouveau fichier</span>
            </span>
            <span
              className={cn(
                "shrink-0 text-lg text-foreground/25",
                ds.transition,
                "group-hover:text-foreground/45",
              )}
              aria-hidden
            >
              ›
            </span>
          </button>
        </div>
      </div>

      <div data-component="workshop-help" className={cn("space-y-1", ds.text.caption)}>
        <p className="text-foreground/50">Besoin d&apos;aide ?</p>
        <p className="text-foreground/40">
          Chaque dessin est vérifié par notre équipe avant fabrication.
        </p>
      </div>
    </aside>
  );
}
