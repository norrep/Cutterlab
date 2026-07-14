import type { ToolChoiceId } from "@/features/home/mock-data";
import type { WorkshopContourFidelity } from "@/features/workshop/import-workshop-drawing";
import {
  labelForMaterialIntent,
  labelForToolType,
  type MaterialIntentId,
} from "@/features/workshop/workshop-types";

/** Libellés Companion — position lame / dessin (pas interprétation du dessin). */
const BLADE_POSITION_LABELS: Record<WorkshopContourFidelity, string> = {
  outside: "Bord extérieur de la lame aligné sur le dessin",
  center: "Centre de la lame aligné sur le dessin",
  inside: "Bord intérieur de la lame aligné sur le dessin",
};

export interface CompanionDecisionContext {
  toolType: ToolChoiceId;
  materialIntent: MaterialIntentId;
  contourFidelity: WorkshopContourFidelity;
}

/** Bénéfices locaux — conséquences des choix utilisateur (sans appel moteur). */
export function buildDecisionConsequenceMessages(context: CompanionDecisionContext): string[] {
  const toolLabel = labelForToolType(context.toolType);
  const materialLabel = labelForMaterialIntent(context.materialIntent);
  const bladePositionLabel = BLADE_POSITION_LABELS[context.contourFidelity];

  return [
    `${toolLabel} retenu pour la fabrication`,
    `Découpe pensée pour ${materialLabel.toLowerCase()}`,
    bladePositionLabel,
  ];
}
