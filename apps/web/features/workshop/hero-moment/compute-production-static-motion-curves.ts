/**
 * Sprint V2.2 — Product Presentation Arc (packshot).
 * Une seule courbe montée + une seule courbe retour. Aucune oscillation.
 */

import { easeInOutSine, easeOutQuint } from "@/features/workshop/hero-moment/hero-moment-config";
import {
  presentationSegmentProgress,
  PRODUCTION_STATIC_LEVITATION,
} from "@/features/workshop/hero-moment/production-static-levitation-config";

/** Poids d'arc 0→1 montée, 1 hold, 1→0 retour — pilote liftY et rotation. */
export function computePresentationArcWeight(elapsedMs: number): number {
  const T = PRODUCTION_STATIC_LEVITATION;
  if (elapsedMs < T.cut) return 0;
  if (elapsedMs < T.apex) {
    const p = presentationSegmentProgress(elapsedMs, T.cut, T.apex);
    return easeOutQuint(p);
  }
  if (elapsedMs < T.hold) return 1;
  if (elapsedMs < T.landed) {
    const p = presentationSegmentProgress(elapsedMs, T.hold, T.landed);
    return 1 - easeInOutSine(p);
  }
  return 0;
}

export function computePresentationArcLiftY(elapsedMs: number, meshVisible: boolean): number {
  const T = PRODUCTION_STATIC_LEVITATION;
  if (!meshVisible) return 0;
  return T.liftY * computePresentationArcWeight(elapsedMs);
}
