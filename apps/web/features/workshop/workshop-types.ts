import type { ToolChoiceId } from "@/features/home/mock-data";

export type UseCaseId = "ceramic" | "pastry" | "polymer" | "other";

export interface WorkshopDraft {
  projectName: string;
  hasDrawing: boolean;
  drawingLabel: string;
  toolType: ToolChoiceId;
  sizeCm: number;
  useCase: UseCaseId | null;
  analysisReady: boolean;
}

export const WORKSHOP_SIZE = { min: 6, max: 15, default: 8 } as const;

export const WORKSHOP_STORAGE_KEY = "cutterlab-workshop-draft";

export const USE_CASE_OPTIONS: { id: UseCaseId; label: string }[] = [
  { id: "ceramic", label: "Céramique" },
  { id: "pastry", label: "Pâtisserie" },
  { id: "polymer", label: "Pâte polymère" },
  { id: "other", label: "Autre usage" },
];

export function createDefaultWorkshopDraft(): WorkshopDraft {
  return {
    projectName: "Feuille botanique",
    hasDrawing: true,
    drawingLabel: "Feuille botanique",
    toolType: "cutter",
    sizeCm: WORKSHOP_SIZE.default,
    useCase: "ceramic",
    analysisReady: true,
  };
}

export function estimateMockPriceEur(): number {
  return 24.9;
}

export function approximateDimensionsMm(sizeCm: number): { width: number; height: number } {
  const base = Math.round(sizeCm * 10);
  return { width: base + 2, height: Math.round(base * 0.9) + 2 };
}

export function labelForToolType(toolType: ToolChoiceId): string {
  return toolType === "cutter" ? "Emporte-pièce" : "Tampon";
}

export function labelForUseCase(useCase: UseCaseId): string {
  return USE_CASE_OPTIONS.find((option) => option.id === useCase)?.label ?? useCase;
}

export function creationAssistantMessage(useCase: UseCaseId): string {
  const messages: Record<UseCaseId, string> = {
    ceramic:
      "Parfait ! Nous optimiserons automatiquement votre outil pour la céramique : hauteur de coupe, renforts et paramètres d’impression.",
    pastry:
      "Parfait ! Nous adapterons automatiquement votre outil pour la pâtisserie : relief, souplesse et finition alimentaire.",
    polymer:
      "Parfait ! Nous optimiserons automatiquement votre outil pour la pâte polymère : finesse du motif et démoulage facile.",
    other:
      "Parfait ! Nous ajusterons automatiquement les paramètres techniques selon votre usage.",
  };
  return messages[useCase];
}
