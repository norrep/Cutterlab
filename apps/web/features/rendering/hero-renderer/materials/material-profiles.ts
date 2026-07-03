/**
 * Profils couleur métier — seule la baseColor varie (DA photographie produit).
 * Shader PLA et propriétés physiques figés dans pla-material-config.ts.
 *
 * Teintes : PLA naturel / ivoire très clair — jamais gris, beige ou crème jaune.
 * Chaque profil doit rester premium sur fond clair (marketing, pas FDM gris).
 */

export type MaterialProfileId = "ceramic" | "pastry" | "polymer" | "generic";

export interface MaterialProfile {
  readonly id: MaterialProfileId;
  readonly color: string;
}

/** PLA naturel ivoire — palette figée DA. */
export const MATERIAL_PROFILES: Record<MaterialProfileId, MaterialProfile> = {
  ceramic: { id: "ceramic", color: "#F6F3EE" },
  pastry: { id: "pastry", color: "#F7F5F1" },
  polymer: { id: "polymer", color: "#F5F4EF" },
  /** Usage générique — même famille ivoire, pas de gris prototype. */
  generic: { id: "generic", color: "#F6F3EE" },
} as const;

/** Profil par défaut Atelier — PLA naturel ivoire. */
export const DEFAULT_MATERIAL_PROFILE_ID: MaterialProfileId = "ceramic";

export function getMaterialProfile(id: MaterialProfileId = DEFAULT_MATERIAL_PROFILE_ID): MaterialProfile {
  return MATERIAL_PROFILES[id];
}
