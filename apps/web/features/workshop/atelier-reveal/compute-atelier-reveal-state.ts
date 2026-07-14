import { ATELIER_REVEAL_CONFIG } from "@/features/workshop/atelier-reveal/atelier-reveal-config";
import { easeOutQuint, HERO_MOMENT_TIMING } from "@/features/workshop/hero-moment/hero-moment-config";
import { PRODUCTION_STATIC_LEVITATION } from "@/features/workshop/hero-moment/production-static-levitation-config";

export interface AtelierRevealState {
  showTable: boolean;
  gridLevel: number;
}

export interface AtelierRevealOptions {
  productionStaticLevitation?: boolean;
}

export function computeAtelierRevealState(
  elapsedMs: number,
  heroEnabled: boolean,
  interactionEnabled: boolean,
  options?: AtelierRevealOptions,
): AtelierRevealState {
  const off: AtelierRevealState = {
    showTable: false,
    gridLevel: 0,
  };

  if (!heroEnabled) {
    return { showTable: true, gridLevel: 1 };
  }

  const gridPresenceMs = options?.productionStaticLevitation
    ? PRODUCTION_STATIC_LEVITATION.cut
    : ATELIER_REVEAL_CONFIG.gridPresenceMs;
  const gridBoostStartMs = options?.productionStaticLevitation
    ? PRODUCTION_STATIC_LEVITATION.landed - 200
    : ATELIER_REVEAL_CONFIG.gridBoostStartMs;
  const { gridBoostMs, gridBaselineLevel } = ATELIER_REVEAL_CONFIG;
  const endPauseMs = options?.productionStaticLevitation
    ? PRODUCTION_STATIC_LEVITATION.landed
    : HERO_MOMENT_TIMING.endPause;

  if (elapsedMs < gridPresenceMs && !interactionEnabled) return off;

  if (interactionEnabled || elapsedMs >= endPauseMs) {
    return { showTable: true, gridLevel: 1 };
  }

  let gridLevel = gridBaselineLevel;
  if (elapsedMs >= gridBoostStartMs) {
    const t = Math.min(1, (elapsedMs - gridBoostStartMs) / gridBoostMs);
    gridLevel = gridBaselineLevel + (1 - gridBaselineLevel) * easeOutQuint(t);
  }

  return { showTable: true, gridLevel };
}
