import { ATELIER_REVEAL_CONFIG } from "@/features/workshop/atelier-reveal/atelier-reveal-config";
import { easeOutQuint, HERO_MOMENT_TIMING } from "@/features/workshop/hero-moment/hero-moment-config";

export interface AtelierRevealState {
  /** Plateau table visible (décor). */
  showTable: boolean;
  /** 0…1 — baseline → boost léger post-contact. */
  gridLevel: number;
}

export function computeAtelierRevealState(
  elapsedMs: number,
  heroEnabled: boolean,
  interactionEnabled: boolean,
): AtelierRevealState {
  const off: AtelierRevealState = {
    showTable: false,
    gridLevel: 0,
  };

  /** Hero désactivé (ex. production_mesh_static) — plateau + grille immédiats. */
  if (!heroEnabled) {
    return { showTable: true, gridLevel: 1 };
  }

  const { gridPresenceMs, gridBoostStartMs, gridBoostMs, gridBaselineLevel } =
    ATELIER_REVEAL_CONFIG;

  if (elapsedMs < gridPresenceMs && !interactionEnabled) return off;

  if (interactionEnabled || elapsedMs >= HERO_MOMENT_TIMING.endPause) {
    return { showTable: true, gridLevel: 1 };
  }

  let gridLevel = gridBaselineLevel;
  if (elapsedMs >= gridBoostStartMs) {
    const t = Math.min(1, (elapsedMs - gridBoostStartMs) / gridBoostMs);
    gridLevel = gridBaselineLevel + (1 - gridBaselineLevel) * easeOutQuint(t);
  }

  return { showTable: true, gridLevel };
}
