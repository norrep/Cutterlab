"use client";

import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { ManualCropEditor } from "@/features/workshop/ManualCropEditor";
import { DEFAULT_MANUAL_CROP } from "@/features/workshop/import-workshop-drawing";
import type { WorkshopManualCropBox } from "@/features/workshop/import-workshop-drawing";
import { cn } from "@/lib/cn";

interface ImportCropStepProps {
  imageUrl: string;
  initialCrop?: WorkshopManualCropBox | null;
  applying?: boolean;
  onValidate: (crop: WorkshopManualCropBox) => void;
  onCancel?: () => void;
}

/** Étape recadrage plein écran — seule action visible avant l'Atelier. */
export function ImportCropStep({
  imageUrl,
  initialCrop,
  applying = false,
  onValidate,
  onCancel,
}: ImportCropStepProps) {
  return (
    <div
      data-component="import-crop-step"
      className="fixed inset-0 z-50 flex items-center justify-center bg-background/92 p-4 backdrop-blur-sm md:p-8"
      role="dialog"
      aria-modal="true"
      aria-labelledby="import-crop-title"
    >
      <SurfaceCard
        className={cn(
          "w-full max-w-4xl border-border/70 bg-surface px-5 py-6 shadow-xl md:px-8 md:py-8",
        )}
      >
        <ManualCropEditor
          variant="step"
          imageUrl={imageUrl}
          initialCrop={initialCrop ?? DEFAULT_MANUAL_CROP}
          applying={applying}
          stepTitle="Vérifiez le dessin détecté"
          onApply={onValidate}
          onCancel={onCancel}
        />
      </SurfaceCard>
    </div>
  );
}
