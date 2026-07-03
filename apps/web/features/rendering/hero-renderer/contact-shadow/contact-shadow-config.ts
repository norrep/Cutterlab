/**
 * Ombre — composition DA (dense au pied, trainée cohérente, disparition progressive).
 * docs/rendering/DA_PHOTO_TARGET.md
 */

import {
  HERO_STUDIO_KEY,
  heroShadowCatcherOffset,
  heroShadowLightPosition,
} from "@/features/rendering/hero-renderer/lighting/studio-light-config";

export interface HeroContactLayerConfig {
  opacity: number;
  scale: number;
  blur: number;
  far: number;
  near: number;
  resolution: number;
  color: string;
  smooth: boolean;
  offset: readonly [number, number, number];
}

export interface HeroDirectionalShadowConfig {
  enabled: boolean;
  position: readonly [number, number, number];
  shadowOpacity: number;
  shadowColor: string;
  mapSize: number;
  radius: number;
  bias: number;
  /** Rayon du catcher circulaire (unités scène). */
  catcherScale: number;
  catcherOffset: readonly [number, number, number];
}

export interface HeroContactShadowConfig {
  enabled: boolean;
  contact: HeroContactLayerConfig;
  directional: HeroDirectionalShadowConfig;
  frames: number;
}

/** Preset étape 2 — contact centré, discret. */
export const HERO_CONTACT_SHADOW_CONFIG: HeroContactShadowConfig = {
  enabled: true,
  contact: {
    opacity: 0.018,
    scale: 1.32,
    blur: 2.1,
    far: 0.09,
    near: 0,
    resolution: 512,
    color: "#1e1c1a",
    smooth: true,
    offset: [0, -0.0015, 0],
  },
  directional: {
    enabled: true,
    position: heroShadowLightPosition(HERO_STUDIO_KEY.position, 2.0),
    shadowOpacity: 0.17,
    shadowColor: "#2a2826",
    mapSize: 1024,
    radius: 32,
    bias: -0.00006,
    catcherScale: 1.05,
    catcherOffset: heroShadowCatcherOffset(HERO_STUDIO_KEY.position, 0.21),
  },
  frames: Infinity,
};
