/**
 * Configuration HDRI / IBL — Hero Product Renderer étape 1.
 * IBL minimale : fond neutre pour le rig directionnel. Matériau PLA figé — ne pas monter l'IBL pour compenser.
 */

import { HERO_STUDIO_LIGHTING } from "@/features/rendering/hero-renderer/lighting/studio-light-config";

/** Presets drei disponibles — warehouse = gris neutre, le plus sobre pour PLA ivoire. */
export type HeroEnvironmentPreset = "warehouse" | "studio" | "apartment";

export interface HeroEnvironmentConfig {
  enabled: boolean;
  /** Preset HDRI drei (PMREM auto). */
  preset: HeroEnvironmentPreset;
  /** Intensité IBL scene — basse (photographie, pas matière). */
  environmentIntensity: number;
  /** Résolution PMREM — 256 mobile-friendly, 512 desktop. */
  resolution: number;
}

/** IBL enveloppante — lift ivoire sans brillance (base validée blanc). */
export const HERO_ENVIRONMENT_CONFIG: HeroEnvironmentConfig = {
  enabled: true,
  preset: "apartment",
  environmentIntensity: 0.58,
  resolution: 512,
};

/** @deprecated Préférer HeroStudioLighting — conservé pour réexports. */
export const HERO_ENVIRONMENT_SUPPLEMENTAL_LIGHTING = {
  ambient: HERO_STUDIO_LIGHTING.ambient,
  key: HERO_STUDIO_LIGHTING.keySoftbox,
  fill: HERO_STUDIO_LIGHTING.fillPanel,
  rim: HERO_STUDIO_LIGHTING.rim,
} as const;
