import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import {
  computeDimensionsFromMaxAndAspect,
  type WorkshopSizeInfo,
} from "@/features/workshop/workshop-types";
import type { WorkshopDraft } from "@/features/workshop/workshop-types";
import { withPreviewCacheBust } from "@/features/workshop/workshop-preview-fixture";

type WorkshopDisplayDraft = Pick<
  WorkshopDraft,
  | "hasDrawing"
  | "importSessionId"
  | "importStatus"
  | "analysisReady"
  | "importStep"
  | "pipelineStatus"
  | "lastValidPreview"
  | "preview"
  | "previewRevision"
  | "lastAppliedCleaning"
  | "sourceType"
>;

/** Preview affichable — GLB validé (pas un manifest contour seul). */
export function isDisplayableWorkshopPreview(
  preview: PreviewAssetView | null | undefined,
  previewRevision: number,
): boolean {
  if (!preview?.modelUrl) return false;
  return previewRevision > 0;
}

export function hasStaleWorkshopPreview(input: {
  lastValidPreview: PreviewAssetView | null;
  previewRevision: number;
}): boolean {
  return isDisplayableWorkshopPreview(input.lastValidPreview, input.previewRevision);
}

/** Preview 3D à afficher dans le viewport — évite manifest contour sans GLB. */
function withPreviewRevision(
  preview: PreviewAssetView,
  revision: number,
): PreviewAssetView {
  if (revision <= 0) return preview;
  const bust = (url?: string) => (url ? withPreviewCacheBust(url, revision) : url);
  return {
    ...preview,
    modelUrl: bust(preview.modelUrl) ?? preview.modelUrl,
    detectedContour: preview.detectedContour
      ? {
          ...preview.detectedContour,
          svgUrl: bust(preview.detectedContour.svgUrl),
          points: preview.detectedContour.points,
        }
      : preview.detectedContour,
  };
}

export function resolveWorkshopDisplayPreview(
  draft: Pick<
    WorkshopDisplayDraft,
    | "lastValidPreview"
    | "preview"
    | "previewRevision"
    | "lastAppliedCleaning"
    | "sourceType"
  >,
): PreviewAssetView | null {
  const candidate = draft.lastValidPreview ?? draft.preview;
  if (!candidate?.modelUrl) return null;

  const glbReady =
    draft.previewRevision > 0 ||
    draft.lastAppliedCleaning !== null ||
    draft.sourceType === "svg";

  if (!glbReady) return null;

  return withPreviewRevision(candidate, Math.max(1, draft.previewRevision));
}

export function isWorkshopPipelineProcessing(
  pipelineStatus: WorkshopDraft["pipelineStatus"],
): boolean {
  return (
    pipelineStatus === "cleaning" ||
    pipelineStatus === "waitingForPreview" ||
    pipelineStatus === "generatingPreview"
  );
}

/** Reprend le pipeline si la session est prête mais le GLB n'a jamais été généré (ex. navigation accueil → atelier). */
export function shouldRecoverWorkshopPipeline(draft: WorkshopDisplayDraft): boolean {
  if (!draft.hasDrawing || !draft.importSessionId) return false;
  if (draft.importStatus !== "ready" || !draft.analysisReady) return false;
  if (draft.importStep !== "atelier") return false;
  if (isWorkshopPipelineProcessing(draft.pipelineStatus)) return false;
  return resolveWorkshopDisplayPreview(draft) === null;
}

/** Aligne le manifest sur la taille physique choisie par l'utilisateur (pas le crop en pixels). */
export function alignPreviewWorkshopSize(
  preview: PreviewAssetView,
  targetMaxDimensionMm: number,
): PreviewAssetView {
  const ratio =
    preview.workshopSize?.aspectRatio && preview.workshopSize.aspectRatio > 0
      ? preview.workshopSize.aspectRatio
      : 1;
  const { width, height } = computeDimensionsFromMaxAndAspect(targetMaxDimensionMm, ratio);
  const workshopSize: WorkshopSizeInfo = {
    maxDimensionMm: targetMaxDimensionMm,
    computedWidthMm: width,
    computedHeightMm: height,
    aspectRatio: ratio,
    sizeClass: preview.workshopSize?.sizeClass ?? "MEDIUM",
  };
  return {
    ...preview,
    workshopSize,
  };
}

export function resolveWorkshopDimensionsAspectRatio(input: {
  draftAspectRatio: number;
  preview: PreviewAssetView | null;
}): number {
  const fromPreview = input.preview?.workshopSize?.aspectRatio;
  if (fromPreview && fromPreview > 0) return fromPreview;
  return input.draftAspectRatio > 0 ? input.draftAspectRatio : 1;
}
