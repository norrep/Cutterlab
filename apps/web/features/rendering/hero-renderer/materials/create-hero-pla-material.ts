import * as THREE from "three";
import {
  HERO_PLA_MATERIAL_CONFIG,
  type HeroPlaMaterialConfig,
} from "@/features/rendering/hero-renderer/materials/pla-material-config";

const SHADER_CACHE_KEY = "hero-pla-matte-stable-v3";

/**
 * Matériau PLA mat unique — baseColor injectée, propriétés physiques constantes.
 * Volume / creux : N8AO post-process, pas de hack AO shader.
 */
export function createHeroPlaMaterial(
  color: string,
  config: HeroPlaMaterialConfig = HERO_PLA_MATERIAL_CONFIG,
): THREE.MeshStandardMaterial {
  const material = new THREE.MeshStandardMaterial({
    color,
    roughness: config.roughness,
    metalness: config.metalness,
    emissive: color,
    emissiveIntensity: config.emissiveIntensity,
    envMapIntensity: config.envMapIntensity,
    flatShading: false,
  });

  material.onBeforeCompile = (shader) => {
    shader.uniforms.uMicroRoughness = { value: config.microRoughness };
    shader.uniforms.uMicroDiffuse = { value: config.microDiffuse };

    shader.vertexShader = `
      varying vec3 vPlaWorldPos;
      ${shader.vertexShader}
    `.replace(
      "#include <worldpos_vertex>",
      `#include <worldpos_vertex>
      vPlaWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;`,
    );

    shader.fragmentShader = `
      uniform float uMicroRoughness;
      uniform float uMicroDiffuse;
      varying vec3 vPlaWorldPos;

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
        diffuseColor.rgb *= 1.0 + (_plaMixD - 0.5) * uMicroDiffuse;`,
      );
  };

  material.customProgramCacheKey = () => SHADER_CACHE_KEY;
  return material;
}
