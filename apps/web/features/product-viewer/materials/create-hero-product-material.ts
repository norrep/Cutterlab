import * as THREE from "three";
import {
  HERO_PLA_MATERIAL_CONFIG,
  type HeroPlaMaterialConfig,
} from "@/features/rendering/hero-renderer/materials/pla-material-config";

const SHADER_CACHE_KEY = "hero-product-mesh-v2";

/** Contrat testable — le chemin production n'active jamais le discard fragment. */
export const HERO_PRODUCT_DEFAULT_ENABLE_DISCARD = false;
export const HERO_PRODUCT_DEFAULT_SIDE = THREE.FrontSide;

export interface HeroProductMaterialOptions {
  plaColor: string;
  functionalColor: string;
  bandTopY: number;
  bandBottomY: number;
  revealMinY: number;
  revealMaxY: number;
  config?: HeroPlaMaterialConfig;
  /** Dev-only — comparaison hero_current. Production : toujours false. */
  enableDiscard?: boolean;
  side?: THREE.Side;
}

export interface HeroProductMaterialUniforms {
  revealT: number;
  functionalColorT: number;
}

/**
 * Matériau produit unique — bande fonctionnelle shader.
 * Animation Hero = scale groupe + fade court (pas de discard fragment).
 */
export function createHeroProductMaterial(
  options: HeroProductMaterialOptions,
): THREE.MeshStandardMaterial {
  const config = options.config ?? HERO_PLA_MATERIAL_CONFIG;
  const enableDiscard = options.enableDiscard ?? HERO_PRODUCT_DEFAULT_ENABLE_DISCARD;
  const side = options.side ?? HERO_PRODUCT_DEFAULT_SIDE;

  const material = new THREE.MeshStandardMaterial({
    color: options.plaColor,
    roughness: config.roughness,
    metalness: config.metalness,
    emissive: options.plaColor,
    emissiveIntensity: config.emissiveIntensity,
    envMapIntensity: config.envMapIntensity,
    flatShading: false,
    side,
    transparent: false,
    opacity: 1,
    depthWrite: true,
    depthTest: true,
  });

  const uniforms: Record<string, { value: unknown }> = {
    uFunctionalColorT: { value: 1 },
    uFunctionalColor: { value: new THREE.Color(options.functionalColor) },
    uBandTopY: { value: options.bandTopY },
    uBandBottomY: { value: options.bandBottomY },
    uMicroRoughness: { value: config.microRoughness },
    uMicroDiffuse: { value: config.microDiffuse },
  };

  if (enableDiscard) {
    uniforms.uRevealT = { value: 1 };
    uniforms.uRevealMinY = { value: options.revealMinY };
    uniforms.uRevealMaxY = { value: options.revealMaxY };
  }

  material.onBeforeCompile = (shader) => {
    material.userData.shader = shader;
    material.userData.enableDiscard = enableDiscard;
    Object.assign(shader.uniforms, uniforms);

    shader.vertexShader = `
      varying vec3 vPlaWorldPos;
      varying vec3 vGeometryPos;
      ${shader.vertexShader}
    `
      .replace(
        "#include <begin_vertex>",
        `#include <begin_vertex>
        vGeometryPos = position;`,
      )
      .replace(
        "#include <worldpos_vertex>",
        `#include <worldpos_vertex>
        vPlaWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;`,
      );

    const discardUniforms = enableDiscard
      ? `
      uniform float uRevealT;
      uniform float uRevealMinY;
      uniform float uRevealMaxY;
    `
      : "";

    const discardBlock = enableDiscard
      ? `
        float revealPlane = mix(uRevealMinY, uRevealMaxY, clamp(uRevealT, 0.0, 1.0));
        if (vGeometryPos.y > revealPlane + 0.00015) {
          discard;
        }
      `
      : "";

    shader.fragmentShader = `
      uniform float uFunctionalColorT;
      uniform vec3 uFunctionalColor;
      uniform float uBandTopY;
      uniform float uBandBottomY;
      uniform float uMicroRoughness;
      uniform float uMicroDiffuse;
      ${discardUniforms}
      varying vec3 vPlaWorldPos;
      varying vec3 vGeometryPos;

      float plaHash(vec3 p) {
        return fract(sin(dot(p, vec3(12.9898, 78.233, 45.164))) * 43758.5453);
      }

      ${shader.fragmentShader}
    `
      .replace(
        "#include <roughnessmap_fragment>",
        `#include <roughnessmap_fragment>
        float _plaFine = plaHash(vPlaWorldPos * 148.0);
        float _plaCoarse = plaHash(vPlaWorldPos * 41.0);
        float _plaMix = _plaFine * 0.62 + _plaCoarse * 0.38;
        roughnessFactor = clamp(roughnessFactor + (_plaMix - 0.5) * uMicroRoughness, 0.78, 0.92);`,
      )
      .replace(
        "#include <color_fragment>",
        `#include <color_fragment>
        float _plaFineD = plaHash(vPlaWorldPos * 148.0);
        float _plaCoarseD = plaHash(vPlaWorldPos * 41.0);
        float _plaMixD = _plaFineD * 0.62 + _plaCoarseD * 0.38;
        diffuseColor.rgb *= 1.0 + (_plaMixD - 0.5) * uMicroDiffuse;

        ${discardBlock}

        float bandT = smoothstep(uBandBottomY, uBandBottomY + 0.0008, vGeometryPos.y)
          * (1.0 - smoothstep(uBandTopY - 0.0008, uBandTopY, vGeometryPos.y));
        vec3 functional = mix(diffuseColor.rgb, uFunctionalColor, bandT * clamp(uFunctionalColorT, 0.0, 1.0));
        diffuseColor.rgb = mix(diffuseColor.rgb, functional, step(0.001, bandT * uFunctionalColorT));`,
      );
  };

  material.customProgramCacheKey = () =>
    `${SHADER_CACHE_KEY}:${enableDiscard ? "discard" : "solid"}:${side}`;
  return material;
}

export function updateHeroProductMaterialUniforms(
  material: THREE.MeshStandardMaterial,
  uniforms: HeroProductMaterialUniforms,
): void {
  const shader = material.userData.shader as
    | { uniforms: Record<string, { value: number }> }
    | undefined;
  if (!shader?.uniforms) return;
  if (shader.uniforms.uRevealT) shader.uniforms.uRevealT.value = uniforms.revealT;
  if (shader.uniforms.uFunctionalColorT) {
    shader.uniforms.uFunctionalColorT.value = uniforms.functionalColorT;
  }
}
