"use client";

import { useRouter } from "next/navigation";
import { ImportZone } from "@/components/ui/ImportZone";
import { createDefaultWorkshopDraft, WORKSHOP_STORAGE_KEY } from "@/features/workshop/workshop-types";

export function HeroImport() {
  const router = useRouter();

  function goToWorkshop() {
    const draft = createDefaultWorkshopDraft();
    window.localStorage.setItem(WORKSHOP_STORAGE_KEY, JSON.stringify(draft));
    router.push("/workshop");
  }

  return (
    <ImportZone
      size="hero"
      tone="expressive"
      onActivate={goToWorkshop}
      title="Importez votre dessin"
      hint="Glissez-déposez ou cliquez — nous préparons votre outil dans l'Atelier"
      formats="SVG · PNG · JPG"
      ctaLabel="Créer mon outil →"
      aria-label="Importer un dessin et créer mon outil — ouvrir l'Atelier"
    />
  );
}
