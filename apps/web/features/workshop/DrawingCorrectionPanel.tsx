"use client";

import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { RangeField, ToggleField } from "@/components/ui/RangeField";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";
import type { WorkshopCleaningSettings } from "@/features/workshop/import-workshop-drawing";
import type { CleaningSettingsChangeOptions } from "@/features/workshop/useWorkshopDraft";

interface DrawingCorrectionPanelProps {
  cleaning: WorkshopCleaningSettings;
  pipelineError: string | null;
  sourceType: "svg" | "image" | null;
  onOpenCropAdjust?: () => void;
  onCleaningChange: (
    cleaning: WorkshopCleaningSettings,
    options?: CleaningSettingsChangeOptions,
  ) => void;
  onRetry: () => void;
  onRevert: () => void;
}

/** Corrections raster — recadrage + nettoyage. */
export function DrawingCorrectionPanel({
  cleaning,
  pipelineError,
  sourceType,
  onOpenCropAdjust,
  onCleaningChange,
  onRetry,
  onRevert,
}: DrawingCorrectionPanelProps) {
  const offerCropAdjust = sourceType === "image" && Boolean(onOpenCropAdjust);

  return (
    <SurfaceCard
      data-component="drawing-correction"
      className={cn(
        ds.spacing.stackMd,
        "border-border/60 bg-surface",
      )}
    >
      {pipelineError ? (
        <p className="text-xs leading-relaxed text-foreground/50" role="status">
          {pipelineError === "La mise à jour a pris trop de temps — réessayez."
            ? "La mise à jour a pris trop de temps."
            : pipelineError}{" "}
          <button
            type="button"
            className="text-foreground/65 underline decoration-foreground/25 underline-offset-2 hover:text-foreground"
            onClick={onRetry}
          >
            Réessayer
          </button>
          {onRevert ? (
            <>
              {" · "}
              <button
                type="button"
                className="text-foreground/65 underline decoration-foreground/25 underline-offset-2 hover:text-foreground"
                onClick={onRevert}
              >
                Revenir au contour précédent
              </button>
            </>
          ) : null}
        </p>
      ) : null}

      {offerCropAdjust ? (
        <button
          type="button"
          data-drawing-crop-adjust
          className={cn(
            "flex w-full items-center gap-3 rounded-button border border-border/70 px-4 py-3 text-left",
            ds.transition,
            "hover:border-foreground/20 hover:bg-background/40",
          )}
          onClick={onOpenCropAdjust}
        >
          <span className="text-lg opacity-80" aria-hidden>
            ⬚
          </span>
          <span className="min-w-0 flex-1 space-y-0.5">
            <span className="block text-sm font-medium text-foreground">Recadrer</span>
            <span className={ds.text.caption}>Ajuster la zone utilisée du dessin</span>
          </span>
        </button>
      ) : null}

      <RangeField
        id="cleaning-smooth"
        label="Lisser le contour"
        hint="Par défaut 1 — nettoie le bruit sans adoucir fortement. Augmentez pour lisser davantage."
        min={0}
        max={8}
        step={1}
        value={cleaning.smooth}
        onChange={(smooth) => onCleaningChange({ ...cleaning, smooth }, { apply: true })}
      />

      <RangeField
        id="cleaning-denoise"
        label="Supprimer le bruit"
        hint="Enlève les petits points parasites — sans toucher au trait principal."
        min={0}
        max={8}
        step={1}
        value={cleaning.denoise}
        onChange={(denoise) => onCleaningChange({ ...cleaning, denoise }, { apply: true })}
      />

      <ToggleField
        id="cleaning-invert"
        label="Inverser clair / foncé"
        hint="Si le fond est sombre et le trait clair."
        checked={cleaning.invert}
        onChange={(invert) => onCleaningChange({ ...cleaning, invert }, { apply: true })}
      />
    </SurfaceCard>
  );
}
