import * as THREE from "three";
import {
  HERO_PLA_MATERIAL_CONFIG,
  type HeroPlaMaterialConfig,
} from "@/features/rendering/hero-renderer/materials/pla-material-config";

const SHADER_CACHE_KEY = "hero-product-mesh-v1";

export interface HeroProductMaterialOptions {
  plaColor: string;
  functionalColor: string;
  bandTopY: number;
  bandBottomY: number;
  revealMinY: number;
  revealMaxY: number;
  config?: HeroPlaMaterialConfig;
}

export interface HeroProductMaterialUniforms {
  revealT: number;
  functionalColorT: number;
}

/**
 * Matériau produit unique — révélation verticale + bande fonctionnelle shader.
 * Ne modifie jamais la géométrie.
 */
export function createHeroProductMaterial(
  options: HeroProductMaterialOptions,
): THREE.MeshStandardMaterial {
  const config = options.config ?? HERO_PLA_MATERIAL_CONFIG;
  const material = new THREE.MeshStandardMaterial({
    color: options.plaColor,
    roughness: config.roughness,
    metalness: config.metalness,
    emissive: options.plaColor,
    emissiveIntensity: config.emissiveIntensity,
    envMapIntensity: config.envMapIntensity,
    flatShading: false,
    side: THREE.DoubleSide,
  });

  const uniforms = {
    uRevealT: { value: 1 },
    uRevealMinY: { value: options.revealMinY },
    uRevealMaxY: { value: options.revealMaxY },
    uFunctionalColorT: { value: 1 },
    uFunctionalColor: { value: new THREE.Color(options.functionalColor) },
    uBandTopY: { value: options.bandTopY },
    uBandBottomY: { value: options.bandBottomY },
    uMicroRoughness: { value: config.microRoughness },
    uMicroDiffuse: { value: config.microDiffuse },
  };

  material.onBeforeCompile = (shader) => {
    material.userData.shader = shader;
    Object.assign(shader.uniforms, uniforms);

    shader.vertexShader = `
      varying vec3 vPlaWorldPos;
      varying vec3 vLocalPos;
      ${shader.vertexShader}
    `
      .replace(
        "#include <begin_vertex>",
        `#include <begin_vertex>
        vLocalPos = transformed;`,
      )
      .replace(
        "#include <worldpos_vertex>",
        `#include <worldpos_vertex>
        vPlaWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;`,
      );

    shader.fragmentShader = `
      uniform float uRevealT;
      uniform float uRevealMinY;
      uniform float uRevealMaxY;
      uniform float uFunctionalColorT;
      uniform vec3 uFunctionalColor;
      uniform float uBandTopY;
      uniform float uBandBottomY;
      uniform float uMicroRoughness;
      uniform float uMicroDiffuse;
      varying vec3 vPlaWorldPos;
      varying vec3 vLocalPos;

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

        float revealPlane = mix(uRevealMinY, uRevealMaxY, clamp(uRevealT, 0.0, 1.0));
        if (vLocalPos.y > revealPlane + 0.00015) {
          discard;
        }

        float bandT = smoothstep(uBandBottomY, uBandBottomY + 0.0008, vLocalPos.y)
          * (1.0 - smoothstep(uBandTopY - 0.0008, uBandTopY, vLocalPos.y));
        vec3 functional = mix(diffuseColor.rgb, uFunctionalColor, bandT * clamp(uFunctionalColorT, 0.0, 1.0));
        diffuseColor.rgb = mix(diffuseColor.rgb, functional, step(0.001, bandT * uFunctionalColorT));`,
      );
  };

  material.customProgramCacheKey = () => SHADER_CACHE_KEY;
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
