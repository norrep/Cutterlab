"use client";

import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";
import type {
  WorkshopCleaningSettings,
  WorkshopContourFidelity,
} from "@/features/workshop/import-workshop-drawing";
import type { CleaningSettingsChangeOptions } from "@/features/workshop/useWorkshopDraft";

/** Position de la lame par rapport au dessin — pas une interprétation du dessin. */
export const BLADE_POSITION_OPTIONS: {
  value: WorkshopContourFidelity;
  label: string;
  recommended?: boolean;
}[] = [
  { value: "outside", label: "Bord extérieur de la lame" },
  { value: "center", label: "Centre de la lame", recommended: true },
  { value: "inside", label: "Bord intérieur de la lame" },
];

interface BladePositionFieldProps {
  cleaning: WorkshopCleaningSettings;
  onCleaningChange: (
    cleaning: WorkshopCleaningSettings,
    options?: CleaningSettingsChangeOptions,
  ) => void;
  className?: string;
}

export function BladePositionField({
  cleaning,
  onCleaningChange,
  className,
}: BladePositionFieldProps) {
  const selected = cleaning.contourFidelity;

  return (
    <section
      data-component="blade-position"
      data-blade-position-param="contourFidelity"
      className={cn(ds.spacing.stackSm, className)}
    >
      <div>
        <h3 className={ds.text.label}>Le dessin correspond à...</h3>
        <p className={cn(ds.text.caption, "mt-1")}>
          Détermine quelle partie de la lame suivra exactement votre dessin.
        </p>
      </div>

      <fieldset className="m-0 min-w-0 border-0 p-0">
        <legend className="sr-only">Position de la lame par rapport au dessin</legend>
        <div className="space-y-1">
          {BLADE_POSITION_OPTIONS.map((option) => {
            const isSelected = selected === option.value;
            return (
              <label
                key={option.value}
                data-blade-position={option.value}
                className={cn(
                  "flex cursor-pointer items-center gap-2.5 rounded-button px-2 py-1.5",
                  ds.transition,
                  isSelected ? "bg-accent-lime/8" : "hover:bg-foreground/[0.03]",
                )}
              >
                <input
                  type="radio"
                  name="blade-position"
                  value={option.value}
                  checked={isSelected}
                  onChange={() =>
                    onCleaningChange(
                      { ...cleaning, contourFidelity: option.value },
                      { apply: true },
                    )
                  }
                  className="h-3.5 w-3.5 shrink-0 accent-accent-lime"
                />
                <span className="min-w-0 text-sm leading-snug text-foreground/85">
                  {option.label}
                  {option.recommended ? (
                    <span className="ml-1.5 text-[11px] font-medium text-accent-lime">
                      (recommandé)
                    </span>
                  ) : null}
                </span>
              </label>
            );
          })}
        </div>
      </fieldset>
    </section>
  );
}
