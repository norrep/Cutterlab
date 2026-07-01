import type { ToolChoiceId } from "@/features/home/mock-data";

export type PreviewStageId = "idle" | "drawing" | "contour" | "preview3d" | "final";

export interface WorkshopAdvancedSettings {
  edgeOffsetMm: number;
  smoothCorners: boolean;
}

export interface WorkshopDraft {
  hasDrawing: boolean;
  drawingLabel: string;
  toolType: ToolChoiceId;
  sizeCm: number;
  /** Cutter: hauteur de coupe · Stamp: profondeur du relief */
  depthMm: number;
  solidity: number;
  detailLevel: number;
  brandMark: boolean;
  advanced: WorkshopAdvancedSettings;
  previewStage: PreviewStageId;
}

export const WORKSHOP_SIZE = { min: 6, max: 15, default: 8 } as const;

export const WORKSHOP_DEPTH = {
  cutter: { min: 8, max: 20, default: 12, label: "Hauteur de coupe", unit: "mm" },
  stamp: { min: 2, max: 8, default: 4, label: "Profondeur du relief", unit: "mm" },
} as const;

export const WORKSHOP_STORAGE_KEY = "cutterlab-workshop-draft";

export function createDefaultWorkshopDraft(): WorkshopDraft {
  return {
    hasDrawing: false,
    drawingLabel: "",
    toolType: "cutter",
    sizeCm: WORKSHOP_SIZE.default,
    depthMm: WORKSHOP_DEPTH.cutter.default,
    solidity: 65,
    detailLevel: 70,
    brandMark: false,
    advanced: {
      edgeOffsetMm: 0,
      smoothCorners: true,
    },
    previewStage: "idle",
  };
}

export function estimateMockPriceEur(draft: WorkshopDraft): number {
  const base = draft.toolType === "cutter" ? 22 : 18;
  const sizeFactor = (draft.sizeCm - WORKSHOP_SIZE.min) * 1.2;
  const brandExtra = draft.brandMark ? 3 : 0;
  return Math.round(base + sizeFactor + brandExtra);
}

export function resolvePreviewStage(draft: WorkshopDraft): PreviewStageId {
  if (!draft.hasDrawing) return "idle";
  if (draft.previewStage !== "idle" && draft.previewStage !== "drawing") {
    return draft.previewStage;
  }
  return "drawing";
}

export function labelForToolType(toolType: ToolChoiceId): string {
  return toolType === "cutter" ? "Emporte-pièce" : "Tampon";
}
