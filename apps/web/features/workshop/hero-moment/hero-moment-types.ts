export type HeroAnimationMode =
  | "multi_region"
  | "single_product"
  | "production_static";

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
  /** 0→1 — présentation statique (production_static). */
  presentationT: number;
  interactionEnabled: boolean;
  extrudeT: number;
  liftY: number;
  /** Décalage Z lévitation (production_static). */
  liftZ: number;
  /** Inclinaison envol — pitch (X), yaw (Y), roll (Z), radians. */
  flightRotationX: number;
  flightRotationY: number;
  flightRotationZ: number;
  /** Instrumentation legacy — toujours 1 en `production_static` (V2.2). */
  extrudeScaleX: number;
  extrudeScaleY: number;
  extrudeScaleZ: number;
}
