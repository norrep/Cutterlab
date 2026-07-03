import { NoToneMapping, type WebGLRenderer, type WebGLRenderTarget } from "three";
import { N8AOPass } from "n8ao";
import type { Camera, Scene } from "three";

/**
 * N8AOPass linéaire — scène sans tone mapping inline, AgX via OutputPass ensuite.
 */
export class HeroN8AOPass extends N8AOPass {
  constructor(scene: Scene, camera: Camera, width?: number, height?: number) {
    super(scene, camera, width, height);
  }

  render(
    renderer: WebGLRenderer,
    writeBuffer: WebGLRenderTarget,
    readBuffer: WebGLRenderTarget,
    deltaTime: number,
    maskActive: boolean,
  ): void {
    const previousToneMapping = renderer.toneMapping;
    renderer.toneMapping = NoToneMapping;
    super.render(renderer, writeBuffer, readBuffer, deltaTime, maskActive);
    renderer.toneMapping = previousToneMapping;
  }
}
