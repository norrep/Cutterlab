"use client";

import { useRouter } from "next/navigation";
import { ImportZone } from "@/components/ui/ImportZone";

export function HeroImport() {
  const router = useRouter();

  function goToWorkshop() {
    router.push("/workshop");
  }

  return (
    <ImportZone
      size="hero"
      onActivate={goToWorkshop}
      title="Importez votre dessin"
      hint="Glissez-déposez ou cliquez — nous préparons votre outil dans l'Atelier"
      formats="SVG · PNG · JPG"
      ctaLabel="Créer mon outil →"
      aria-label="Importer un dessin et créer mon outil — ouvrir l'Atelier"
    />
  );
}
