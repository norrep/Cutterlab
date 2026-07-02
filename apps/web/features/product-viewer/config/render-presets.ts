/**
 * Presets de rendu ProductViewer — fond, lumières, matériau, ombre, tone mapping.
 * Modifier le preset "hero" pour ajuster toute la mise en scène d'un coup.
 */

export type RenderPresetId = "hero";

export interface HeroMaterialPreset {
  color: string;
  roughness: number;
  metalness: number;
  emissive: string;
  emissiveIntensity: number;
  curvatureAo: number;
  edgeWarmth: number;
  edgeCatch: number;
  specularBoost: number;
  roughnessVariation: number;
  cavityDarken: number;
}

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
  material: HeroMaterialPreset;
}

/** Hero Product Render — studio photo premium, objet désirable et lisible. */
export const HERO_RENDER_PRESET: RenderPreset = {
  id: "hero",
  surfaceGradient:
    "radial-gradient(ellipse 92% 78% at 50% 36%, #ffffff 0%, #faf2e6 38%, #e8d5bc 100%)",
  canvasClearColor: "#ebe0d0",
  toneMappingExposure: 1.34,
  lighting: {
    ambient: { intensity: 0.026, color: "#fff3ea" },
    key: {
      position: [5.4, 6.2, 2.4],
      intensity: 2.22,
      color: "#ffc978",
    },
    fill: {
      position: [-2.6, 2.6, 4.4],
      intensity: 0.028,
      color: "#fff8f2",
    },
    rim: {
      position: [-2.4, 5.4, -5.2],
      intensity: 0.68,
      color: "#fffdf8",
    },
    top: {
      position: [0.6, 9.5, 1.2],
      intensity: 0.48,
      color: "#fff0dc",
    },
    hemisphere: {
      sky: "#fffffe",
      ground: "#b5a594",
      intensity: 0.09,
    },
  },
  shadow: {
    radius: 0.44,
    opacity: 1,
    centerAlpha: 0.1,
    midAlpha: 0.034,
    color: { r: 42, g: 30, b: 22 },
  },
  material: {
    color: "#fffffa",
    roughness: 0.36,
    metalness: 0,
    emissive: "#fff6eb",
    emissiveIntensity: 0.055,
    curvatureAo: 0.44,
    edgeWarmth: 0.1,
    edgeCatch: 0.22,
    specularBoost: 0.16,
    roughnessVariation: 0.055,
    cavityDarken: 0.34,
  },
};

const PRESETS: Record<RenderPresetId, RenderPreset> = {
  hero: HERO_RENDER_PRESET,
};

export function getRenderPreset(id: RenderPresetId = "hero"): RenderPreset {
  return PRESETS[id];
}
