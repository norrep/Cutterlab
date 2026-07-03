"use client";

import { useEffect, useState } from "react";

export type HeroQualityTier = "desktop" | "mobile";

function detectHeroQualityTier(): HeroQualityTier {
  if (typeof window === "undefined") return "desktop";
  const coarsePointer = window.matchMedia("(pointer: coarse)").matches;
  const narrowViewport = window.matchMedia("(max-width: 768px)").matches;
  return coarsePointer || narrowViewport ? "mobile" : "desktop";
}

/** Tier qualité Hero Renderer — N8AO actif uniquement sur desktop. */
export function useHeroQualityTier(): HeroQualityTier {
  const [tier, setTier] = useState<HeroQualityTier>(() =>
    typeof window === "undefined" ? "desktop" : detectHeroQualityTier(),
  );

  useEffect(() => {
    const coarse = window.matchMedia("(pointer: coarse)");
    const narrow = window.matchMedia("(max-width: 768px)");
    const refresh = () => setTier(detectHeroQualityTier());

    coarse.addEventListener("change", refresh);
    narrow.addEventListener("change", refresh);
    return () => {
      coarse.removeEventListener("change", refresh);
      narrow.removeEventListener("change", refresh);
    };
  }, []);

  return tier;
}

export function isHeroAoEnabledForTier(
  enabled: boolean,
  autoTier: boolean,
  tier: HeroQualityTier,
): boolean {
  if (!enabled) return false;
  if (!autoTier) return true;
  return tier === "desktop";
}

export function isHeroFxaaEnabledForTier(
  enabled: boolean,
  autoTier: boolean,
  tier: HeroQualityTier,
): boolean {
  if (!enabled) return false;
  if (!autoTier) return true;
  return tier === "desktop";
}
