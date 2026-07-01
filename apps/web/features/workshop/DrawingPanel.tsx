"use client";

import Link from "next/link";

interface DrawingPanelProps {
  drawingLabel: string;
  analysisReady: boolean;
  onReplaceDrawing: () => void;
}

export function DrawingPanel({
  drawingLabel,
  analysisReady,
  onReplaceDrawing,
}: DrawingPanelProps) {
  return (
    <aside
      data-component="drawing-panel"
      className="flex flex-col gap-6 lg:gap-8"
    >
      <Link
        href="/"
        className="inline-flex items-center gap-2 text-sm text-foreground/60 transition-colors hover:text-foreground"
      >
        <span aria-hidden>←</span>
        Retour à l&apos;accueil
      </Link>

      <div className="space-y-6 rounded-card border border-border bg-surface p-5 shadow-card md:p-6">
        <div data-drawing-block className="space-y-4">
          <h2 className="text-base font-semibold text-foreground">Mon dessin</h2>

          <div className="flex items-start gap-4">
            <div
              data-drawing-thumbnail
              className="flex h-20 w-20 shrink-0 items-center justify-center overflow-hidden rounded-card border border-accent-lime/25 bg-gradient-to-br from-[#F5F0E8] to-[#EDE6DC] p-2"
            >
              <svg viewBox="0 0 64 64" className="h-full w-full" aria-hidden>
                <path
                  d="M18 46 Q32 18 46 46 Q38 40 32 46 Q26 40 18 46"
                  fill="none"
                  stroke="#1A1A1A"
                  strokeWidth="2"
                  strokeLinecap="round"
                />
              </svg>
            </div>
            <div className="min-w-0 flex-1 space-y-3">
              <p className="truncate text-sm font-medium text-foreground">
                {drawingLabel}
              </p>
              <button
                type="button"
                className="rounded-button border border-border bg-background px-3.5 py-2 text-sm font-medium text-foreground transition-colors hover:border-accent-lime/40"
              >
                Modifier
              </button>
              <p className="text-xs leading-relaxed text-foreground/50">
                Recadrer, lisser, ajuster
              </p>
            </div>
          </div>

          <div className="border-t border-border/60 pt-4">
            <button
              type="button"
              onClick={onReplaceDrawing}
              className="rounded-button border border-border bg-surface px-3.5 py-2 text-sm font-medium text-foreground transition-colors hover:border-accent-lime/40"
            >
              Importer un nouveau dessin
            </button>
            <p className="mt-2 text-xs text-foreground/50">Changer de fichier</p>
          </div>
        </div>

        {analysisReady ? (
          <div
            data-analysis-status="ready"
            className="space-y-2 rounded-card border border-accent-lime/20 bg-accent-lime/5 px-4 py-4"
          >
            <p className="text-sm font-medium text-foreground">Dessin analysé</p>
            <p className="text-sm leading-relaxed text-foreground/65">
              Votre dessin est propre et exploitable.
            </p>
            <p className="text-sm font-semibold text-foreground">Tout est prêt !</p>
          </div>
        ) : null}
      </div>

      <div
        data-component="workshop-help"
        className="rounded-card border border-border/60 bg-background/60 px-4 py-4 text-xs leading-relaxed text-foreground/50"
      >
        Besoin d&apos;aide ? Chaque dessin est vérifié par notre équipe avant
        fabrication.
      </div>
    </aside>
  );
}
