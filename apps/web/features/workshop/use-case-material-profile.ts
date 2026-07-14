import type { MaterialProfileId } from "@/features/rendering/hero-renderer/materials/material-profiles";
import type { MaterialIntentId } from "@/features/workshop/workshop-types";

/** MaterialIntent Atelier → teinte PLA (couleur seule, shader identique). */
export function materialProfileForIntent(materialIntent: MaterialIntentId): MaterialProfileId {
  const map: Record<MaterialIntentId, MaterialProfileId> = {
    clay: "ceramic",
    food_dough: "pastry",
    creative_dough: "generic",
    polymer_clay: "polymer",
  };
  return map[materialIntent];
}
