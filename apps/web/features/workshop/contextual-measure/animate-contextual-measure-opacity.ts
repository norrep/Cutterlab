import { CONTEXTUAL_MEASURE_CONFIG } from "@/features/workshop/contextual-measure/contextual-measure-config";

export function shouldShowContextualMeasure(
  engaged: boolean,
  holdUntilMs: number,
  nowMs: number,
): boolean {
  return engaged || nowMs < holdUntilMs;
}

/** Avance l'opacité vers la cible selon le sens du fondu. */
export function stepContextualMeasureOpacity(
  current: number,
  shouldShow: boolean,
  deltaMs: number,
): number {
  const target = shouldShow ? 1 : 0;
  if (Math.abs(current - target) < 0.001) return target;

  const fadeMs = shouldShow
    ? CONTEXTUAL_MEASURE_CONFIG.fadeInMs
    : CONTEXTUAL_MEASURE_CONFIG.fadeOutMs;
  const step = deltaMs / fadeMs;

  return shouldShow
    ? Math.min(1, current + step)
    : Math.max(0, current - step);
}
