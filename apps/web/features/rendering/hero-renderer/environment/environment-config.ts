/**
 * Configuration HDRI / IBL — Hero Product Renderer étape 1.
 * IBL minimale : fond neutre pour le rig directionnel. Matériau PLA figé — ne pas monter l'IBL pour compenser.
 */

import { HERO_STUDIO_LIGHTING } from "@/features/rendering/hero-renderer/lighting/studio-light-config";

/** Presets drei disponibles — warehouse = gris neutre, le plus sobre pour PLA ivoire. */
export type HeroEnvironmentPreset = "warehouse" | "studio" | "apartment";

/** HDR servi localement — évite la dépendance CDN drei (raw.githack). */
export const HERO_ENVIRONMENT_HDRI = "/hdri/empty_warehouse_01_1k.hdr";

export interface HeroEnvironmentConfig {
  enabled: boolean;
  /** Preset drei (legacy) — ignoré si hdriFile est défini. */
  preset: HeroEnvironmentPreset;
  /** Fichier HDR local (public/). */
  hdriFile: string;
  /** Intensité IBL scene — basse (photographie, pas matière). */
  environmentIntensity: number;
  /** Résolution PMREM — 256 mobile-friendly, 512 desktop. */
  resolution: number;
}

/** IBL enveloppante — lift ivoire sans brillance (base validée blanc). */
export const HERO_ENVIRONMENT_CONFIG: HeroEnvironmentConfig = {
  enabled: true,
  preset: "warehouse",
  hdriFile: HERO_ENVIRONMENT_HDRI,
  environmentIntensity: 0.58,
  resolution: 512,
};

/** @deprecated Préférer HeroStudioLighting — conservé pour réexports. */
export const HERO_ENVIRONMENT_SUPPLEMENTAL_LIGHTING = {
  ambient: HERO_STUDIO_LIGHTING.ambient,
  key: HERO_STUDIO_LIGHTING.keySoftbox,
  wall: HERO_STUDIO_LIGHTING.wallSoftbox,
  fill: HERO_STUDIO_LIGHTING.fillPanel,
} as const;
