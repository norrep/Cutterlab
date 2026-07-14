/**
 * Ombre portée directionnelle — lumière key + catcher circulaire.
 */

import {
  HERO_STUDIO_KEY,
  heroShadowCatcherOffset,
  heroShadowLightPosition,
} from "@/features/rendering/hero-renderer/lighting/studio-light-config";

export interface HeroDirectionalShadowConfig {
  enabled: boolean;
  position: readonly [number, number, number];
  shadowOpacity: number;
  shadowColor: string;
  mapSize: number;
  radius: number;
  bias: number;
  catcherScale: number;
  catcherOffset: readonly [number, number, number];
}

export const HERO_DIRECTIONAL_SHADOW_CONFIG: HeroDirectionalShadowConfig = {
  enabled: true,
  position: heroShadowLightPosition(HERO_STUDIO_KEY.position, 2.0),
  shadowOpacity: 0.13,
  shadowColor: "#2a2826",
  mapSize: 1024,
  radius: 34,
  bias: -0.00006,
  catcherScale: 1.55,
  catcherOffset: heroShadowCatcherOffset(HERO_STUDIO_KEY.position, 0.21),
};
