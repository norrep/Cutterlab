/**
 * Presets de rendu ProductViewer — fond, lumières, ombre, tone mapping.
 * Couleur matière : voir material-profiles (Hero Renderer).
 * Palette alignée globals.css : #fafaf8, #ffffff, #f5f0e8, #ede6dc — pas de dominante jaune.
 */

import type { MaterialProfileId } from "@/features/rendering/hero-renderer/materials/material-profiles";
import { DEFAULT_MATERIAL_PROFILE_ID } from "@/features/rendering/hero-renderer/materials/material-profiles";

export type RenderPresetId = "hero";

export interface DirectionalLightPreset {
  position: readonly [number, number, number];
  intensity: number;
  color: string;
}

export interface RenderPreset {
  id: RenderPresetId;
  /** Fond CSS — dégradé radial, sans texture ni géométrie 3D. */
  surfaceGradient: string;
  /** Couleur clear WebGL (alpha 0 — le gradient CSS porte le fond). */
  canvasClearColor: string;
  toneMappingExposure: number;
  lighting: {
    ambient: { intensity: number; color: string };
    key: DirectionalLightPreset;
    fill: DirectionalLightPreset;
    rim: DirectionalLightPreset;
    /** Lumière zenithale douce — surfaces internes et dessus des parois. */
    top: DirectionalLightPreset;
    hemisphere: { sky: string; ground: string; intensity: number };
  };
  shadow: {
    radius: number;
    opacity: number;
    centerAlpha: number;
    midAlpha: number;
    color: { r: number; g: number; b: number };
  };
  /** Profil couleur PLA par défaut pour ce preset de scène. */
  materialProfileId: MaterialProfileId;
}

/** Hero Product Render — studio neutre, ivoire calme, intégré à l'UI Cutterlab. */
export const HERO_RENDER_PRESET: RenderPreset = {
  id: "hero",
  surfaceGradient:
    "radial-gradient(ellipse 100% 90% at 50% 42%, #ffffff 0%, #fafaf8 52%, #f5f3ef 100%)",
  canvasClearColor: "#fafaf8",
  toneMappingExposure: 1.14,
  lighting: {
    ambient: { intensity: 0.048, color: "#fafaf8" },
    key: {
      position: [4.8, 6.0, 2.2],
      intensity: 1.48,
      color: "#f8f8f6",
    },
    fill: {
      position: [-2.4, 2.8, 4.2],
      intensity: 0.052,
      color: "#fafaf8",
    },
    rim: {
      position: [-2.0, 5.0, -5.0],
      intensity: 0.38,
      color: "#ffffff",
    },
    top: {
      position: [0.4, 9.0, 1.0],
      intensity: 0.3,
      color: "#f6f6f4",
    },
    hemisphere: {
      sky: "#fafaf8",
      ground: "#e8e8e4",
      intensity: 0.065,
    },
  },
  shadow: {
    radius: 0.48,
    opacity: 1,
    centerAlpha: 0.074,
    midAlpha: 0.024,
    color: { r: 36, g: 34, b: 32 },
  },
  materialProfileId: DEFAULT_MATERIAL_PROFILE_ID,
};

const PRESETS: Record<RenderPresetId, RenderPreset> = {
  hero: HERO_RENDER_PRESET,
};

export function getRenderPreset(id: RenderPresetId = "hero"): RenderPreset {
  return PRESETS[id];
}

export type { MaterialProfileId };
