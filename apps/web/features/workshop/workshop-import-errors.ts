import type { WorkshopImportResponse } from "@/features/workshop/import-workshop-drawing";

const CONTRAST_HINT =
  "Impossible d'analyser ce dessin. Essayez un SVG ou une photo plus contrastée.";

export function resolveWorkshopImportUserMessage(
  result: Pick<WorkshopImportResponse, "error" | "errorCode">,
): string {
  const code = result.errorCode ?? "unknown";
  const detail = result.error?.trim();

  switch (code) {
    case "analyze_failed":
      return detail || CONTRAST_HINT;
    case "mesh_failed":
      return (
        detail ??
        "Échec de génération du mesh 3D. Le contour est peut-être valide — réessayez avec un autre réglage."
      );
    case "preview_failed":
      return (
        detail ??
        "Échec d'export du modèle 3D (GLB). Réessayez ou contactez le support."
      );
    case "dependency_missing":
      return (
        detail ??
        "Dépendance Python manquante côté serveur (Pillow, OpenCV, trimesh…). Vérifiez l'environnement."
      );
    case "format_unknown":
    case "file_missing":
    case "file_empty":
    case "file_too_large":
      return detail ?? "Fichier non accepté.";
    case "timeout":
      return detail ?? "L'analyse a pris trop de temps — réessayez.";
    case "network_error":
      return detail ?? "Impossible de contacter le serveur d'analyse.";
    default:
      return detail ?? "Import impossible — réessayez.";
  }
}

export function logWorkshopImportFailure(
  result: WorkshopImportResponse & { stage?: string; debugMessage?: string },
  context = "import",
): void {
  if (process.env.NODE_ENV !== "development") return;
  const code = result.errorCode ?? "unknown";
  const stage = result.stage ? ` @ ${result.stage}` : "";
  const message = result.error?.trim() || result.debugMessage?.trim() || "raison inconnue";
  // console.warn — évite l'overlay « Console Error » Next.js pour les échecs métier attendus.
  console.warn(`[workshop-import] ${context} failed (${code}${stage}): ${message}`);
}
