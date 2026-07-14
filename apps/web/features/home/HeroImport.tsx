"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ImportZone } from "@/components/ui/ImportZone";
import { useWorkshopDraft } from "@/features/workshop/useWorkshopDraft";

export function HeroImport() {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const { importFile } = useWorkshopDraft();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleFileList(files: FileList | null) {
    const file = files?.[0];
    if (!file) return;

    setBusy(true);
    setError(null);
    const result = await importFile(file);
    setBusy(false);

    if (result.ok) {
      router.push("/workshop");
      return;
    }

    setError(result.error);
  }

  return (
    <div className="space-y-3">
      <input
        ref={inputRef}
        type="file"
        accept=".svg,.png,.jpg,.jpeg,.webp,image/svg+xml,image/png,image/jpeg"
        className="sr-only"
        onChange={(event) => {
          void handleFileList(event.target.files);
          event.target.value = "";
        }}
      />

      <ImportZone
        size="hero"
        tone="expressive"
        onActivate={() => {
          if (!busy) inputRef.current?.click();
        }}
        title={busy ? "Analyse en cours…" : "Importez votre dessin"}
        hint={
          busy
            ? "Cutterlab détecte votre contour — patientez quelques secondes."
            : "Glissez-déposez ou cliquez — nous préparons votre outil dans l'Atelier"
        }
        formats="SVG · PNG · JPG"
        ctaLabel={busy ? "Analyse…" : "Créer mon outil →"}
        aria-label="Importer un dessin et créer mon outil — ouvrir l'Atelier"
      />

      {error ? <p className="text-center text-sm text-foreground/70">{error}</p> : null}
    </div>
  );
}
