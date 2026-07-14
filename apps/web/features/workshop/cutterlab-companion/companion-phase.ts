import type { ToolChoiceId } from "@/features/home/mock-data";
import type {
  WorkshopImportStatus,
  WorkshopPreviewPipelineStatus,
} from "@/features/workshop/workshop-types";

export type CompanionPhase =
  | "greeting"
  | "preparing-tool"
  | "material-adapted"
  | "optimizing"
  | "ready";

export interface ResolveCompanionPhaseInput {
  hasDrawing: boolean;
  importStatus: WorkshopImportStatus;
  pipelineStatus: WorkshopPreviewPipelineStatus;
  previewStale: boolean;
  hasPreview: boolean;
  isGenerateBusy: boolean;
  isContourBusy: boolean;
  materialEngaged?: boolean;
}

export interface CompanionCopy {
  emoji: string;
  title: string;
  subtitle?: string;
}

export function resolveCompanionPhase(input: ResolveCompanionPhaseInput): CompanionPhase {
  const isImporting =
    input.importStatus === "uploading" || input.importStatus === "analyzing";

  if (!input.hasDrawing || isImporting) {
    return "greeting";
  }

  const isPipelineActive =
    input.isGenerateBusy ||
    input.isContourBusy ||
    input.pipelineStatus === "cleaning" ||
    input.pipelineStatus === "generatingPreview" ||
    input.pipelineStatus === "waitingForPreview" ||
    input.previewStale;

  if (isPipelineActive) {
    return "optimizing";
  }

  const isReady =
    input.hasPreview &&
    input.importStatus === "ready" &&
    input.pipelineStatus === "ready" &&
    !input.previewStale;

  if (isReady) {
    return "ready";
  }

  if (input.materialEngaged) {
    return "material-adapted";
  }

  return "preparing-tool";
}

export function companionCopyForPhase(
  phase: CompanionPhase,
  toolType: ToolChoiceId,
): CompanionCopy {
  switch (phase) {
    case "greeting":
      return {
        emoji: "🤖",
        title: "Bonjour.",
        subtitle: "Je vais vous aider à préparer votre outil.",
      };
    case "preparing-tool":
      return toolType === "cutter"
        ? { emoji: "🤖", title: "Nous préparons votre emporte-pièce." }
        : { emoji: "🤖", title: "Nous préparons votre tampon." };
    case "material-adapted":
      return {
        emoji: "🤖",
        title: "Très bien.",
        subtitle: "Je vais adapter automatiquement votre outil à cette matière.",
      };
    case "optimizing":
      return { emoji: "🤖", title: "Nous optimisons votre outil." };
    case "ready":
      return { emoji: "✅", title: "Votre outil est prêt." };
  }
}

/** @deprecated */
export function companionTitleForPhase(
  phase: CompanionPhase,
  toolType: ToolChoiceId,
): { emoji: string; text: string } {
  const copy = companionCopyForPhase(phase, toolType);
  return {
    emoji: copy.emoji,
    text: copy.subtitle ? `${copy.title} ${copy.subtitle}` : copy.title,
  };
}

/** Hauteur fixe — titre (2 lignes max) + 3 bénéfices. */
export const COMPANION_FIXED_HEIGHT_CLASS = "h-[9.5rem]";
export const COMPANION_FIXED_BENEFIT_SLOTS = 3;

export function padCompanionBenefitSlots(benefits: string[]): string[] {
  return Array.from({ length: COMPANION_FIXED_BENEFIT_SLOTS }, (_, index) => benefits[index] ?? "");
}
