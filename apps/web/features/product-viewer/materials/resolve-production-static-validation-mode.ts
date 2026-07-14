/** Sprint V2 — gate de validation avant contour / lighting (dev-only). */

export type DevProductionStaticValidationMode =
  | "production_static_reference"
  | "functional_band_only"
  | "functional_band_and_reveal";

export const DEV_PRODUCTION_STATIC_VALIDATION_MODES: {
  id: DevProductionStaticValidationMode;
  label: string;
}[] = [
  {
    id: "production_static_reference",
    label: "Référence statique (V1)",
  },
  {
    id: "functional_band_only",
    label: "Bande verte seule",
  },
  {
    id: "functional_band_and_reveal",
    label: "Bande + reveal",
  },
];

export function resolveDevProductionStaticValidationMode(
  mode: DevProductionStaticValidationMode | undefined,
): DevProductionStaticValidationMode {
  if (
    mode === "functional_band_only" ||
    mode === "functional_band_and_reveal" ||
    mode === "production_static_reference"
  ) {
    return mode;
  }
  return "production_static_reference";
}

export function resolveFunctionalBandEnabledForMode(
  mode: DevProductionStaticValidationMode,
): boolean {
  return (
    mode === "functional_band_only" || mode === "functional_band_and_reveal"
  );
}

export function resolveHeroMomentEnabledForMode(
  mode: DevProductionStaticValidationMode,
): boolean {
  return mode === "functional_band_and_reveal";
}
