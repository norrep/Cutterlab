import type { MaterialProfileId } from "@/features/rendering/hero-renderer/materials/material-profiles";
import type { UseCaseId } from "@/features/workshop/workshop-types";

/** Usage Atelier → teinte PLA (couleur seule, shader identique). */
export function materialProfileForUseCase(useCase: UseCaseId): MaterialProfileId {
  const map: Record<UseCaseId, MaterialProfileId> = {
    ceramic: "ceramic",
    pastry: "pastry",
    polymer: "polymer",
    other: "generic",
  };
  return map[useCase];
}
