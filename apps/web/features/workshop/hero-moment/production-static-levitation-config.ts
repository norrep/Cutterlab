/**
 * Sprint V2.2 — Product Presentation Arc.
 */

export type ProductionStaticPresentationVariant = "product_presentation_arc";

export const PRODUCTION_STATIC_LEVITATION = {
  variant: "product_presentation_arc" satisfies ProductionStaticPresentationVariant,
  startDelayMs: 320,
  reducedMotionMs: 380,
  complete: 2180,

  drawing: 550,
  cut: 620,
  impulseMs: 180,
  impulseEnd: 800,
  apex: 1180,
  hold: 1380,
  landed: 2180,

  liftY: 0.16,

  presentationPitchDeg: -12,
  presentationYawDeg: 18,
  presentationRollDeg: 2,

  functionalBandStartFraction: 0.2,

  markers: {
    jump_cut: 620,
    impulse_end: 800,
    apex: 1180,
    hold: 1380,
    descent_start: 1380,
    orbit_handoff: 2180,
  },
} as const;

export const PRODUCTION_STATIC_REVEAL = {
  durationMs: PRODUCTION_STATIC_LEVITATION.complete,
  startDelayMs: PRODUCTION_STATIC_LEVITATION.startDelayMs,
  startScaleY: 1,
  liftMm: 0,
} as const;

export function presentationSegmentProgress(
  elapsedMs: number,
  start: number,
  end: number,
): number {
  if (elapsedMs <= start) return 0;
  if (elapsedMs >= end) return 1;
  return (elapsedMs - start) / (end - start);
}

/** @deprecated Utiliser `presentationSegmentProgress`. */
export const levitationSegmentProgress = presentationSegmentProgress;

export function resolvePresentationPhase(elapsedMs: number): string {
  const T = PRODUCTION_STATIC_LEVITATION;
  if (elapsedMs < T.drawing) return "drawing";
  if (elapsedMs < T.cut) return "pre_cut";
  if (elapsedMs < T.apex) return "presentation_arc";
  if (elapsedMs < T.hold) return "hold";
  if (elapsedMs < T.landed) return "return_arc";
  return "landed";
}

/** @deprecated Utiliser `resolvePresentationPhase`. */
export const resolveLevitationPhase = resolvePresentationPhase;

export function isMeshVisibleAfterCut(elapsedMs: number): boolean {
  return elapsedMs >= PRODUCTION_STATIC_LEVITATION.cut;
}
