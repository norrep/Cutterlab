import type { HeroQualityTier } from "@/features/rendering/hero-renderer/quality/use-hero-quality-tier";

/** DPR adaptatif — desktop : netteté + FXAA ; mobile : budget préservé. */
export function getHeroViewportDpr(tier: HeroQualityTier): [number, number] {
  return tier === "desktop" ? [1.5, 2] : [1, 1.35];
}
