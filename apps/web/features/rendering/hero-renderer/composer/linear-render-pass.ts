import { NoToneMapping, type WebGLRenderer, type WebGLRenderTarget } from "three";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";

/**
 * RenderPass linéaire — désactive le tone mapping inline pendant le rendu scène.
 * AgX est appliqué ensuite par OutputPass dans le composer.
 */
export class LinearRenderPass extends RenderPass {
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
