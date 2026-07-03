/**
 * Propriétés PLA mat premium — FIGÉ (DA photographie produit).
 * ⚠️ NE PAS MODIFIER : roughness, metalness, envMapIntensity, micro*, shader.
 * Teinte : material-profiles.ts uniquement (ivoire PLA, jamais gris).
 * Toute progression visuelle passe par lighting/ et contact-shadow/.
 */

export interface HeroPlaMaterialConfig {
  roughness: number;
  metalness: number;
  /** Teinte emissive = baseColor × intensity (formule unique pour toutes les couleurs). */
  emissiveIntensity: number;
  envMapIntensity: number;
  /** Micro-variation roughness — imperceptible à 50 cm. */
  microRoughness: number;
  /** Micro-variation diffuse — bruit procédural extrêmement faible. */
  microDiffuse: number;
}

/** PLA mat injecté premium — mat avec micro-reflets diffus qui décrivent les volumes. */
export const HERO_PLA_MATERIAL_CONFIG: HeroPlaMaterialConfig = {
  roughness: 0.86,
  metalness: 0,
  emissiveIntensity: 0.028,
  envMapIntensity: 0.46,
  microRoughness: 0.021,
  microDiffuse: 0.012,
} as const;
