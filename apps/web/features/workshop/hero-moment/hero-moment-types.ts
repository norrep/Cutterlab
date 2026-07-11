export type HeroAnimationMode = "multi_region" | "single_product";

export type HeroMomentPhase =
  | "idle"
  | "detectedContour"
  | "pause"
  | "extruding"
  | "suspend"
  | "drop"
  | "contact"
  | "complete";

export interface HeroMomentState {
  animationMode: HeroAnimationMode;
  phase: HeroMomentPhase;
  phaseProgress: number;
  elapsedMs: number;
  /** Contour détecté visible (trait) */
  showDetectedContour: boolean;
  /** Trait seul — avant / pendant extrusion depuis la ligne */
  contourStrokeOnly: boolean;
  /** Atténuation du trait quand le volume 3D prend le relais */
  contourLineOpacity: number;
  showTab: boolean;
  /** Poignée + renforts montés en scène (après extrusion) */
  accessoriesActive: boolean;
  /** 0→1 — épaississement poignée en suspension */
  handleThickenT: number;
  /** 0→1 — renforts qui montent / se tracent en suspension */
  ribTraceT: number;
  /** 0→1 — révélation verticale mesh unique (Phase 2) */
  revealT: number;
  /** 0→1 — apparition couleur fonctionnelle shader */
  functionalColorT: number;
  interactionEnabled: boolean;
  extrudeT: number;
  liftY: number;
  /** Inclinaison envol — pitch (X), yaw (Y), roll (Z), radians. */
  flightRotationX: number;
  flightRotationY: number;
  flightRotationZ: number;
}
