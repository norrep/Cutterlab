import {
  easeInOutSine,
  easeInQuint,
  easeOutCubic,
  easeOutQuint,
  HERO_MOMENT_DROP_HANG_FRACTION,
  HERO_MOMENT_FLIGHT_ROTATION,
  HERO_MOMENT_HANDLE_ASCENT_START,
  HERO_MOMENT_LIFT_ASCENT_START,
  HERO_MOMENT_LIFT_Y,
  HERO_MOMENT_RIB_ASCENT_START,
  HERO_MOMENT_RIB_STAGGER,
  HERO_MOMENT_ROTATION_GESTURE_START,
  HERO_MOMENT_TIMING,
} from "@/features/workshop/hero-moment/hero-moment-config";
import {
  computeProductionStaticLevitationState,
  productionStaticIdleWaiting,
} from "@/features/workshop/hero-moment/compute-production-static-levitation-state";
import type { HeroAnimationMode, HeroMomentPhase, HeroMomentState } from "@/features/workshop/hero-moment/hero-moment-types";

const T = HERO_MOMENT_TIMING;
const FLIGHT = HERO_MOMENT_FLIGHT_ROTATION;
const DEG = Math.PI / 180;
const pitchPeak = FLIGHT.pitchPeakDeg * DEG;
const yawPeak = FLIGHT.yawPeakDeg * DEG;
const HALF_PI = Math.PI / 2;

function phaseAt(elapsedMs: number): HeroMomentPhase {
  if (elapsedMs < T.detectedContour) return "detectedContour";
  if (elapsedMs < T.pause) return "pause";
  if (elapsedMs < T.extrude) return "extruding";
  if (elapsedMs < T.suspend) return "suspend";
  if (elapsedMs < T.drop) return "drop";
  if (elapsedMs < T.contact) return "contact";
  return "complete";
}

function segmentProgress(elapsedMs: number, start: number, end: number): number {
  if (elapsedMs <= start) return 0;
  if (elapsedMs >= end) return 1;
  return (elapsedMs - start) / (end - start);
}

const ascentSpan = T.extrude - T.pause;
const handleStartMs = T.pause + ascentSpan * HERO_MOMENT_HANDLE_ASCENT_START;
const ribStartMs = T.pause + ascentSpan * HERO_MOMENT_RIB_ASCENT_START;
const functionalColorStartMs = T.pause + ascentSpan * 0.55;

/** Montée unifiée — même courbe pour extrusion et envol. */
function ascentEase(elapsedMs: number): number {
  if (elapsedMs <= T.pause) return 0;
  if (elapsedMs >= T.extrude) return 1;
  return easeOutQuint(segmentProgress(elapsedMs, T.pause, T.extrude));
}

/** Envol vertical — démarre après l'extrusion, monte haut en fin de phase. */
function liftEase(elapsedMs: number): number {
  if (elapsedMs <= T.pause) return 0;
  if (elapsedMs >= T.extrude) return 1;
  const p = segmentProgress(elapsedMs, T.pause, T.extrude);
  if (p <= HERO_MOMENT_LIFT_ASCENT_START) return 0;
  return easeOutQuint((p - HERO_MOMENT_LIFT_ASCENT_START) / (1 - HERO_MOMENT_LIFT_ASCENT_START));
}

/**
 * Progression rotation 0–1 — ease-in-out sinusoïdal.
 * Une seule courbe, dérivée nulle au départ et à l'arrivée.
 */
function rotationSmoothT(elapsedMs: number): number {
  if (elapsedMs <= T.pause) return 0;
  if (elapsedMs >= T.extrude) return 1;
  const p = segmentProgress(elapsedMs, T.pause, T.extrude);
  if (p <= HERO_MOMENT_ROTATION_GESTURE_START) return 0;
  return easeInOutSine(
    (p - HERO_MOMENT_ROTATION_GESTURE_START) / (1 - HERO_MOMENT_ROTATION_GESTURE_START),
  );
}

/** Arc couplé pitch + yaw — même paramètre sin (quart de cercle, C1). */
function flightArcWeight(u: number): number {
  return Math.sin(Math.min(1, Math.max(0, u)) * HALF_PI);
}

/** Progression normalisée de la chute (0 = sommet, 1 = contact). */
function dropProgress(elapsedMs: number): number {
  if (elapsedMs <= T.suspend) return 0;
  if (elapsedMs >= T.drop) return 1;
  return segmentProgress(elapsedMs, T.suspend, T.drop);
}

/**
 * Courbe de chute — accroche au sommet puis accélération forte (easeInQuint).
 * Donne l'impression d'un objet lourd qui lâche pris.
 */
function dropEase(p: number): number {
  const hang = HERO_MOMENT_DROP_HANG_FRACTION;
  if (p <= hang) return 0;
  const fall = (p - hang) / (1 - hang);
  return easeInQuint(fall);
}

/**
 * Progression linéaire de chute après l'accroche au sommet (0 = suspend, 1 = contact).
 */
function dropFallProgress(elapsedMs: number): number {
  const p = dropProgress(elapsedMs);
  const hang = HERO_MOMENT_DROP_HANG_FRACTION;
  if (p <= hang) return 0;
  return (p - hang) / (1 - hang);
}

/**
 * Retour rotation miroir de la montée — easeInOutSine sur la chute effective,
 * indépendant de l'easeInQuint vertical (la lame retombe vite, l'inclinaison se redresse en douceur).
 */
function dropRotationArc(elapsedMs: number): number {
  const fall = dropFallProgress(elapsedMs);
  return flightArcWeight(1 - easeInOutSine(fall));
}

/**
 * Arc fluide unique — pitch et yaw synchronisés, pose stable au sommet,
 * retour miroir sinusoïdal à la chute.
 */
function computeFlightRotation(
  t: number,
): Pick<HeroMomentState, "flightRotationX" | "flightRotationY" | "flightRotationZ"> {
  const zero = { flightRotationX: 0, flightRotationY: 0, flightRotationZ: 0 };
  if (t < T.pause) return zero;

  if (t >= T.pause && t < T.extrude) {
    const arc = flightArcWeight(rotationSmoothT(t));
    return {
      flightRotationX: pitchPeak * arc,
      flightRotationY: yawPeak * arc,
      flightRotationZ: 0,
    };
  }

  if (t >= T.extrude && t < T.suspend) {
    return {
      flightRotationX: pitchPeak,
      flightRotationY: yawPeak,
      flightRotationZ: 0,
    };
  }

  if (t >= T.suspend && t < T.drop) {
    const arc = dropRotationArc(t);
    return {
      flightRotationX: pitchPeak * arc,
      flightRotationY: yawPeak * arc,
      flightRotationZ: 0,
    };
  }

  return zero;
}

const idleEnabled: HeroMomentState = {
  animationMode: "multi_region",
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
  ...idleEnabled,
  interactionEnabled: false,
  handleThickenT: 0,
  ribTraceT: 0,
  revealT: 0,
  functionalColorT: 0,
  presentationT: 0,
  extrudeT: 0,
  extrudeScaleX: 1,
  extrudeScaleY: 1,
  extrudeScaleZ: 1,
};

/** État dérivé — contour détecté d'abord, montée unifiée, chute lourde. */
export function computeHeroMomentState(
  elapsedMs: number,
  enabled: boolean,
  active: boolean,
  animationMode: HeroAnimationMode = "multi_region",
  options?: { reducedMotion?: boolean; workshopRotateY180?: boolean },
): HeroMomentState {
  if (!enabled) return idleEnabled;
  if (!active || elapsedMs < 0) {
    if (animationMode === "production_static") return productionStaticIdleWaiting;
    return idleWaiting;
  }

  if (animationMode === "production_static") {
    return computeProductionStaticLevitationState(
      elapsedMs,
      options?.reducedMotion ?? false,
      { workshopRotateY180: options?.workshopRotateY180 ?? false },
    );
  }

  const t = Math.min(elapsedMs, T.endPause);
  const phase = phaseAt(t);
  const rise = ascentEase(t);

  /** Extrusion + envol synchronisés — le cutter s'élève pendant qu'il apparaît. */
  const extrudeT = rise;
  const lift = liftEase(t);
  let liftY = 0;

  if (t >= T.pause && t < T.extrude) {
    liftY = HERO_MOMENT_LIFT_Y * lift;
  } else if (t >= T.extrude && t < T.suspend) {
    liftY = HERO_MOMENT_LIFT_Y;
  } else if (t >= T.suspend && t < T.drop) {
    liftY = HERO_MOMENT_LIFT_Y * (1 - dropEase(dropProgress(t)));
  }

  const flightRotation = computeFlightRotation(t);

  const showDetectedContour = t < T.contact;
  const contourStrokeOnly = t < T.extrude;

  let contourLineOpacity = 0;
  if (t < T.contact) {
    contourLineOpacity = 1;
  }

  const showTab = false;
  const animationComplete = t >= T.endPause;

  let handleThickenT = animationComplete ? 1 : 0;
  let ribTraceT = animationComplete ? 1 : 0;
  let revealT = animationComplete ? 1 : 0;
  let functionalColorT = animationComplete ? 1 : 0;

  if (animationMode === "single_product") {
    if (t >= T.pause && t < T.extrude) {
      revealT = rise;
    } else if (t >= T.extrude) {
      revealT = 1;
    }
    if (t >= functionalColorStartMs && t < T.extrude) {
      functionalColorT = easeOutQuint(
        segmentProgress(t, functionalColorStartMs, T.extrude),
      );
    } else if (t >= T.extrude) {
      functionalColorT = 1;
    }
    handleThickenT = 1;
    ribTraceT = 1;
  } else {
    if (t >= handleStartMs && t < T.extrude) {
      handleThickenT = easeOutQuint(segmentProgress(t, handleStartMs, T.extrude));
    } else if (t >= T.extrude && t < T.endPause) {
      handleThickenT = 1;
    }

    if (t >= ribStartMs && t < T.extrude) {
      ribTraceT = easeOutCubic(segmentProgress(t, ribStartMs, T.extrude));
    } else if (t >= T.extrude && t < T.endPause) {
      ribTraceT = 1;
    }
    revealT = extrudeT;
    functionalColorT = 1;
  }

  const accessoriesActive =
    animationMode === "single_product"
      ? animationComplete || t >= T.pause
      : animationComplete || (t >= handleStartMs && t < T.endPause);

  const interactionEnabled = t >= T.endPause;

  let phaseProgress = 0;
  switch (phase) {
    case "detectedContour":
      phaseProgress = segmentProgress(t, 0, T.detectedContour);
      break;
    case "pause":
      phaseProgress = segmentProgress(t, T.detectedContour, T.pause);
      break;
    case "extruding":
      phaseProgress = rise;
      break;
    case "suspend":
      phaseProgress = segmentProgress(t, T.extrude, T.suspend);
      break;
    case "drop":
      phaseProgress = dropEase(dropProgress(t));
      break;
    case "contact":
      phaseProgress = segmentProgress(t, T.drop, T.contact);
      break;
    case "complete":
      phaseProgress = segmentProgress(t, T.contact, T.endPause);
      break;
    default:
      break;
  }

  return {
    animationMode,
    phase,
    phaseProgress,
    elapsedMs: t,
    showDetectedContour,
    contourStrokeOnly,
    contourLineOpacity,
    showTab,
    accessoriesActive,
    handleThickenT,
    ribTraceT,
    revealT,
    functionalColorT,
    presentationT: 0,
    interactionEnabled,
    extrudeT: animationMode === "single_product" ? revealT : extrudeT,
    liftY,
    liftZ: 0,
    ...flightRotation,
    extrudeScaleX: 1,
    extrudeScaleY: 1,
    extrudeScaleZ: 1,
  };
}

/** Progression d'un renfort avec décalage — ease doux, pas de double quint. */
export function ribStaggerProgress(baseT: number, index: number, count: number): number {
  if (count <= 1) return easeOutCubic(baseT);
  const spread = HERO_MOMENT_RIB_STAGGER * (count - 1);
  const start = index * HERO_MOMENT_RIB_STAGGER;
  if (baseT <= start) return 0;
  return easeOutCubic(Math.min(1, (baseT - start) / Math.max(0.001, 1 - spread)));
}
