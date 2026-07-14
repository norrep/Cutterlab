import type { DevProductionStaticValidationMode } from "@/features/product-viewer/materials/resolve-production-static-validation-mode";

import { resolveHeroMomentEnabledForMode } from "@/features/product-viewer/materials/resolve-production-static-validation-mode";

import { computeHeroMomentState } from "@/features/workshop/hero-moment/compute-hero-moment-state";

import { computePresentationHeroRotation } from "@/features/workshop/hero-moment/compute-presentation-hero-rotation";

import {

  PRODUCTION_STATIC_LEVITATION,

  resolvePresentationPhase,
} from "@/features/workshop/hero-moment/production-static-levitation-config";



export type DevRevealTestState =

  | "static_reference"

  | "reveal_paused_50"

  | "reveal_live";



export type DevRevealFreezeMarker =
  | "jump_cut"
  | "impulse_end"
  | "apex"
  | "hold"
  | "descent_start"
  | "orbit_handoff";



export type DevRevealPlaybackSpeed = 0.25 | 0.5 | 1;



export interface DevRevealControl {

  manualElapsedMs: number | null;

  paused: boolean;

  replayNonce: number;

  playbackSpeed?: DevRevealPlaybackSpeed;

  freezeMarker?: DevRevealFreezeMarker;

}



export function resolveValidationModeForRevealTest(

  state: DevRevealTestState,

): DevProductionStaticValidationMode {

  if (state === "static_reference") return "production_static_reference";

  return "functional_band_and_reveal";

}



export function resolveHeroEnabledForRevealTest(

  state: DevRevealTestState,

  previewRevision: number,

  productionMeshStatic: boolean,

): boolean {

  if (previewRevision < 1) return false;

  if (!productionMeshStatic) return true;

  return resolveHeroMomentEnabledForMode(resolveValidationModeForRevealTest(state));

}



export function resolveMarkerElapsedMs(marker: DevRevealFreezeMarker): number {

  return PRODUCTION_STATIC_LEVITATION.markers[marker];

}



export function resolveDevRevealControl(

  state: DevRevealTestState,

  options: {

    paused: boolean;

    scrubProgress: number;

    replayNonce: number;

    playbackSpeed: DevRevealPlaybackSpeed;

    freezeMarker?: DevRevealFreezeMarker | null;

  },

): DevRevealControl | undefined {

  if (state === "static_reference") return undefined;



  const timelineMs = PRODUCTION_STATIC_LEVITATION.landed;



  if (options.freezeMarker) {

    return {

      manualElapsedMs: resolveMarkerElapsedMs(options.freezeMarker),

      paused: true,

      replayNonce: options.replayNonce,

      playbackSpeed: options.playbackSpeed,

      freezeMarker: options.freezeMarker,

    };

  }



  if (state === "reveal_paused_50") {

    return {

      manualElapsedMs: timelineMs * 0.5,

      paused: true,

      replayNonce: options.replayNonce,

      playbackSpeed: options.playbackSpeed,

    };

  }



  return {

    manualElapsedMs: options.paused ? options.scrubProgress * timelineMs : null,

    paused: options.paused,

    replayNonce: options.replayNonce,

    playbackSpeed: options.playbackSpeed,

  };

}



export function computeProductionStaticRevealMetrics(elapsedMs: number) {

  const state = computeHeroMomentState(

    elapsedMs,

    true,

    elapsedMs >= 0,

    "production_static",

  );

  const presentation = computePresentationHeroRotation({

    presentationWeight: state.presentationT,

  });

  return {

    phase: resolvePresentationPhase(elapsedMs),

    elapsedMs: state.elapsedMs,

    revealT: state.revealT,

    scaleY: 1,

    opacity: state.revealT,

    liftY: state.liftY,

    liftZ: state.liftZ,

    pitchDeg: (state.flightRotationX * 180) / Math.PI,

    yawDeg: (state.flightRotationY * 180) / Math.PI,

    rollDeg: (state.flightRotationZ * 180) / Math.PI,

    finalPitchDeg: (presentation.finalRotationX * 180) / Math.PI,

    finalYawDeg: (presentation.finalRotationY * 180) / Math.PI,

    finalRollDeg: (presentation.finalRotationZ * 180) / Math.PI,

    presentationPitchDeg: presentation.presentationPitchDeg,

    presentationYawDeg: presentation.presentationYawDeg,

    presentationRollDeg: presentation.presentationRollDeg,

    presentationT: state.presentationT,

    bandT: state.functionalColorT,

    orbitEnabled: state.interactionEnabled,

  };

}

