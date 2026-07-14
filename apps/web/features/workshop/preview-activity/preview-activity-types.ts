import type { WorkshopPreviewPipelineStatus } from "@/features/workshop/workshop-types";
import { isPreviewRefiningStatus } from "@/features/workshop/workshop-cleanup-pipeline";

export type PreviewActivity =
  | "idle"
  | "cleaning"
  | "waitingForPreview"
  | "generatingPreview"
  | "loadingPreview";

export function resolvePreviewActivity(
  previewStale: boolean,
  pipelineStatus: WorkshopPreviewPipelineStatus,
): PreviewActivity {
  if (pipelineStatus === "cleaning") return "cleaning";
  if (pipelineStatus === "waitingForPreview") return "waitingForPreview";
  if (pipelineStatus === "generatingPreview") return "generatingPreview";
  if (previewStale && pipelineStatus === "ready") return "loadingPreview";
  return "idle";
}

/** Mise à jour en cours (N1 → N3 → swap GLB). */
export function isWorkshopUpdateActivity(activity: PreviewActivity): boolean {
  return activity !== "idle";
}

export function isRefiningPreviewActivity(activity: PreviewActivity): boolean {
  return isWorkshopUpdateActivity(activity);
}

/** Hero atténué pendant toute la mise à jour. */
export function isWorkshopUpdateVisualActivity(activity: PreviewActivity): boolean {
  return isWorkshopUpdateActivity(activity);
}

/** Pulse du contour (2D + 3D) pendant toute la mise à jour. */
export function isContourPulseActivity(activity: PreviewActivity): boolean {
  return isWorkshopUpdateActivity(activity);
}

/** Reprend un état stale cohérent après rechargement. */
export function hydratePreviewStale(
  pipelineStatus: WorkshopPreviewPipelineStatus,
): boolean {
  return isPreviewRefiningStatus(pipelineStatus);
}
