import {
  resolveDevProductionStaticValidationMode,
  resolveFunctionalBandEnabledForMode,
  resolveHeroMomentEnabledForMode,
} from "@/features/product-viewer/materials/resolve-production-static-validation-mode";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

assert(
  resolveDevProductionStaticValidationMode(undefined) === "production_static_reference",
  "défaut référence",
);
assert(
  !resolveFunctionalBandEnabledForMode("production_static_reference"),
  "référence sans bande",
);
assert(
  resolveFunctionalBandEnabledForMode("functional_band_only"),
  "bande seule active",
);
assert(
  resolveHeroMomentEnabledForMode("functional_band_and_reveal"),
  "reveal uniquement en mode combiné",
);
assert(
  !resolveHeroMomentEnabledForMode("functional_band_only"),
  "pas de reveal en bande seule",
);

console.log("resolve-production-static-validation-mode.test.ts — OK");
