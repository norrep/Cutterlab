import { easeOutQuint } from "@/features/workshop/hero-moment/hero-moment-config";
import {
  computePresentationArcLiftY,
  computePresentationArcWeight,
} from "@/features/workshop/hero-moment/compute-production-static-motion-curves";
import { computePresentationHeroRotation } from "@/features/workshop/hero-moment/compute-presentation-hero-rotation";
import {
  isMeshVisibleAfterCut,
  presentationSegmentProgress,
  PRODUCTION_STATIC_LEVITATION,
  resolvePresentationPhase,
} from "@/features/workshop/hero-moment/production-static-levitation-config";
import type { HeroMomentPhase, HeroMomentState } from "@/features/workshop/hero-moment/hero-moment-types";

const idleRest: HeroMomentState = {
  animationMode: "production_static",
  phase: "idle",
  phaseProgress: 0,
  elapsedMs: 0,
  showDetectedContour: false,
  contourStrokeOnly: true,
  contourLineOpacity: 0,
  showTab: false,
  accessoriesActive: false,
  handleThickenT: 1,
  ribTraceT: 1,
  revealT: 1,
  functionalColorT: 1,
  presentationT: 0,
  interactionEnabled: true,
  extrudeT: 1,
  liftY: 0,
  liftZ: 0,
  flightRotationX: 0,
  flightRotationY: 0,
  flightRotationZ: 0,
  extrudeScaleX: 1,
  extrudeScaleY: 1,
  extrudeScaleZ: 1,
};

const idleWaiting: HeroMomentState = {
  ...idleRest,
  interactionEnabled: false,
  revealT: 0,
  functionalColorT: 0,
  presentationT: 0,
  extrudeT: 0,
};

function mapPhaseLabel(label: string): HeroMomentPhase {
  switch (label) {
    case "drawing":
      return "detectedContour";
    case "pre_cut":
      return "pause";
    case "presentation_arc":
      return "extruding";
    case "hold":
      return "suspend";
    case "return_arc":
      return "drop";
    default:
      return "complete";
  }
}

function computeContourOpacity(elapsedMs: number): number {
  const T = PRODUCTION_STATIC_LEVITATION;
  if (elapsedMs >= T.cut) return 0;
  if (elapsedMs < T.drawing) return 1;
  const cutProgress = presentationSegmentProgress(elapsedMs, T.drawing, T.cut);
  return 1 + 0.15 * Math.sin(cutProgress * Math.PI);
}

function computeReducedMotionState(elapsedMs: number): HeroMomentState {
  const duration = PRODUCTION_STATIC_LEVITATION.reducedMotionMs;
  const t = Math.min(Math.max(elapsedMs, 0), duration);
  const complete = t >= duration;
  const cutAt = Math.max(50, duration * 0.18);
  const meshVisible = t >= cutAt;
  return {
    ...idleRest,
    phase: complete ? "complete" : "extruding",
    phaseProgress: complete ? 1 : 0,
    elapsedMs: t,
    revealT: meshVisible ? 1 : 0,
    functionalColorT: complete ? 1 : 0,
    presentationT: 0,
    extrudeT: meshVisible ? 1 : 0,
    interactionEnabled: complete,
    showDetectedContour: !meshVisible,
    contourLineOpacity: meshVisible ? 0 : 1,
    liftY: 0,
    liftZ: 0,
    flightRotationX: 0,
    flightRotationY: 0,
    flightRotationZ: 0,
    extrudeScaleX: 1,
    extrudeScaleY: 1,
    extrudeScaleZ: 1,
  };
}

export function computeProductionStaticLevitationState(
  elapsedMs: number,
  reducedMotion = false,
  options?: { workshopRotateY180?: boolean },
): HeroMomentState {
  if (reducedMotion) return computeReducedMotionState(elapsedMs);

  const T = PRODUCTION_STATIC_LEVITATION;
  const t = Math.min(Math.max(elapsedMs, 0), T.landed);
  const phaseLabel = resolvePresentationPhase(t);
  const phase = mapPhaseLabel(phaseLabel);
  const complete = t >= T.landed;
  const meshVisible = isMeshVisibleAfterCut(t);
  const revealT = meshVisible ? 1 : 0;
  const presentationT = computePresentationArcWeight(t);
  const liftY = computePresentationArcLiftY(t, meshVisible);

  const rotation = computePresentationHeroRotation({
    presentationWeight: presentationT,
    workshopRotateY180: options?.workshopRotateY180 ?? false,
  });

  const bandStart = T.cut + (T.apex - T.cut) * T.functionalBandStartFraction;
  let functionalColorT = complete ? 1 : 0;
  if (t >= bandStart && t < T.apex) {
    functionalColorT = easeOutQuint(presentationSegmentProgress(t, bandStart, T.apex));
  } else if (t >= T.apex && t < T.landed) {
    functionalColorT = 1;
  }

  return {
    ...idleRest,
    phase,
    phaseProgress: presentationT,
    elapsedMs: t,
    showDetectedContour: t < T.cut,
    contourStrokeOnly: t < T.cut,
    contourLineOpacity: computeContourOpacity(t),
    revealT,
    functionalColorT,
    presentationT,
    extrudeT: revealT,
    interactionEnabled: complete,
    liftY,
    liftZ: 0,
    flightRotationX: rotation.rotationX,
    flightRotationY: rotation.rotationY,
    flightRotationZ: rotation.rotationZ,
    extrudeScaleX: 1,
    extrudeScaleY: 1,
    extrudeScaleZ: 1,
  };
}

export { idleWaiting as productionStaticIdleWaiting, idleRest as productionStaticIdleRest };

export { computePresentationArcWeight } from "@/features/workshop/hero-moment/compute-production-static-motion-curves";
