/**
 * N8AO — hiérarchie DA niveau 4 (renforts secondaires).
 * Intérieur ~10–12 % plus sombre que le contour (pas de lumière creux).
 * docs/rendering/DA_PHOTO_TARGET.md
 */

import type { N8aoQualityMode } from "n8ao";

export interface HeroAoConfig {
  enabled: boolean;
  autoTier: boolean;
  aoRadius: number;
  distanceFalloff: number;
  intensity: number;
  color: string;
  halfRes: boolean;
  qualityMode: N8aoQualityMode;
}

export const HERO_AO_CONFIG: HeroAoConfig = {
  enabled: true,
  autoTier: true,
  aoRadius: 0.22,
  distanceFalloff: 1.25,
  intensity: 1.06,
  color: "#1c1b19",
  halfRes: false,
  qualityMode: "Medium",
};
