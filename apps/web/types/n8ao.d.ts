declare module "n8ao" {
  import type { Camera, Color, Scene } from "three";
  import { Pass } from "three/addons/postprocessing/Pass.js";

  export type N8aoQualityMode = "Performance" | "Low" | "Medium" | "High" | "Ultra";

  export interface N8aoConfiguration {
    aoRadius: number;
    distanceFalloff: number;
    intensity: number;
    color: Color;
    halfRes: boolean;
    gammaCorrection: boolean;
    depthAwareUpsampling: boolean;
    transparencyAware: boolean;
  }

  export class N8AOPass extends Pass {
    constructor(scene: Scene, camera: Camera, width?: number, height?: number);
    configuration: N8aoConfiguration;
    setQualityMode(mode: N8aoQualityMode): void;
    setDisplayMode(mode: string): void;
  }
}
