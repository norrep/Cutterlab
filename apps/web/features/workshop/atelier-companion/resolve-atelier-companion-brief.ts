import type { AtelierCompanionBrief } from "@/features/workshop/atelier-companion/atelier-companion-types";
import {
  resolvePreviewActivity,
  type PreviewActivity,
} from "@/features/workshop/preview-activity/preview-activity-types";
import type {
  WorkshopImportStatus,
  WorkshopPreviewPipelineStatus,
} from "@/features/workshop/workshop-types";

const ANALYSE_BRIEF: AtelierCompanionBrief = {
  continuityKey: "import",
  title: "Analyse de votre dessin",
  description: "Nous recherchons les contours les plus fidèles.",
};

const UPDATE_TITLE = "Votre outil évolue";

const UPDATE_PHASE_COPY: Record<
  Exclude<PreviewActivity, "idle">,
  Pick<AtelierCompanionBrief, "description">
> = {
  cleaning: {
    description: "Nous affinons son contour.",
  },
  waitingForPreview: {
    description: "Son contour se précise.",
  },
  generatingPreview: {
    description: "Nous lui donnons du volume.",
  },
  loadingPreview: {
    description: "L'aperçu final se prépare.",
  },
};

function updateBrief(activity: Exclude<PreviewActivity, "idle">): AtelierCompanionBrief {
  return {
    continuityKey: "workshop-update",
    title: UPDATE_TITLE,
    ...UPDATE_PHASE_COPY[activity],
  };
}

export function resolveAtelierCompanionBrief(
  hasDrawing: boolean,
  importStatus: WorkshopImportStatus,
  pipelineStatus: WorkshopPreviewPipelineStatus,
  previewStale: boolean,
): AtelierCompanionBrief | null {
  if (!hasDrawing) return null;

  if (importStatus === "uploading" || importStatus === "analyzing") {
    return ANALYSE_BRIEF;
  }

  const activity = resolvePreviewActivity(previewStale, pipelineStatus);

  if (activity !== "idle") {
    return updateBrief(activity);
  }

  return null;
}
