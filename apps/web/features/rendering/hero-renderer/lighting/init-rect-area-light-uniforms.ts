import { RectAreaLightUniformsLib } from "three/addons/lights/RectAreaLightUniformsLib.js";

let initialized = false;

/** Doit s'exécuter avant la première compilation de matériau (area lights). */
export function initHeroRectAreaLightUniforms(): void {
  if (initialized) return;
  RectAreaLightUniformsLib.init();
  initialized = true;
}
