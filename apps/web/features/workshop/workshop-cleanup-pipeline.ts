import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import type { WorkshopPreviewPipelineStatus } from "@/features/workshop/import-workshop-drawing";

/** Timeout contour (Niveau 1 — vectorisation). */
export const CONTOUR_JOB_TIMEOUT_MS = 20_000;

/** Timeout génération GLB (Niveau 2). */
export const GENERATE_JOB_TIMEOUT_MS = 45_000;

/** Debounce avant envoi contour. */
export const CLEANUP_DEBOUNCE_MS = 300;

/** Debounce trailing avant génération 3D — uniquement après pause utilisateur. */
export const GENERATE_DEBOUNCE_MS = 2_500;

/** Watchdog N1 contour uniquement. */
export const CONTOUR_WATCHDOG_MS = 25_000;

/** Watchdog absolu sur toute la chaîne (legacy). */
export const CLEANUP_WATCHDOG_MS = 60_000;

export function isContourBusyStatus(
  status: WorkshopPreviewPipelineStatus,
): boolean {
  return status === "cleaning";
}

export function isWaitingForPreviewStatus(
  status: WorkshopPreviewPipelineStatus,
): boolean {
  return status === "waitingForPreview";
}

export function isGenerateBusyStatus(
  status: WorkshopPreviewPipelineStatus,
): boolean {
  return status === "generatingPreview";
}

export function isPreviewRefiningStatus(
  status: WorkshopPreviewPipelineStatus,
): boolean {
  return (
    isContourBusyStatus(status) ||
    isWaitingForPreviewStatus(status) ||
    isGenerateBusyStatus(status)
  );
}

/** @deprecated Utiliser CONTOUR_JOB_TIMEOUT_MS / GENERATE_JOB_TIMEOUT_MS */
export const CLEANUP_JOB_TIMEOUT_MS = GENERATE_JOB_TIMEOUT_MS;

export const CLEANUP_INTERRUPTED_MESSAGE = "Mise à jour interrompue — réessayez.";

export type CleanupTerminalStatus = Extract<
  WorkshopPreviewPipelineStatus,
  "ready" | "error"
>;

export interface CleanupJobContext {
  jobId: number;
  fallbackPreview: PreviewAssetView | null;
}

export interface CleanupSuccessUpdate {
  preview: PreviewAssetView;
  detectedContourUrl: string | null;
  sourcePreviewUrl?: string | null;
}

export function isCleanupBusyStatus(
  status: WorkshopPreviewPipelineStatus,
): boolean {
  return isPreviewRefiningStatus(status);
}
