"use client";

import { ImportZone } from "@/components/ui/ImportZone";
import { WorkshopSection } from "@/features/workshop/WorkshopSection";

interface DrawingImportSectionProps {
  hasDrawing: boolean;
  drawingLabel: string;
  onImport: () => void;
  onReplace: () => void;
}

export function DrawingImportSection({
  hasDrawing,
  drawingLabel,
  onImport,
  onReplace,
}: DrawingImportSectionProps) {
  return (
    <WorkshopSection
      step={1}
      title="Votre dessin"
      description="Importez ou remplacez l’image qui servira de base à votre outil."
    >
      {hasDrawing ? (
        <div
          data-drawing-status="ready"
          className="flex flex-col gap-4 rounded-card border border-border bg-background p-5"
        >
          <div className="flex items-center gap-4">
            <div
              data-drawing-thumbnail
              className="flex h-16 w-16 shrink-0 items-center justify-center rounded-card border border-accent-lime/30 bg-accent-lime/10 text-xs font-semibold uppercase tracking-wider text-foreground/70"
            >
              SVG
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-foreground">
                {drawingLabel || "Mon dessin"}
              </p>
              <p className="mt-1 text-xs text-foreground/55">
                Contour prêt à être transformé en outil.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onReplace}
            className="self-start rounded-button border border-border bg-surface px-4 py-2 text-sm font-medium text-foreground transition-colors hover:border-accent-lime/40"
          >
            Remplacer le dessin
          </button>
        </div>
      ) : (
        <ImportZone
          size="default"
          onActivate={onImport}
          title="Importez votre dessin"
          hint="Glissez-déposez ou cliquez — SVG, PNG ou JPG"
          formats="SVG · PNG · JPG"
          aria-label="Importer un dessin dans l'Atelier"
        />
      )}
    </WorkshopSection>
  );
}
