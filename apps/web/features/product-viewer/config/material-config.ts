import * as THREE from "three";
import type { HeroMaterialPreset } from "@/features/product-viewer/config/render-presets";
import { HERO_RENDER_PRESET } from "@/features/product-viewer/config/render-presets";

/** @deprecated Utiliser le preset hero via createProductMaterial(preset.material). */
export const PRODUCT_MATERIAL = HERO_RENDER_PRESET.material;

const SHADER_CACHE_KEY = "product-viewer-hero-pla-v2";

export function createProductMaterial(
  config: HeroMaterialPreset = HERO_RENDER_PRESET.material,
): THREE.MeshStandardMaterial {
  const material = new THREE.MeshStandardMaterial({
    color: config.color,
    roughness: config.roughness,
    metalness: config.metalness,
    emissive: config.emissive,
    emissiveIntensity: config.emissiveIntensity,
    flatShading: false,
  });

  material.onBeforeCompile = (shader) => {
    shader.uniforms.uCurvatureAo = { value: config.curvatureAo };
    shader.uniforms.uEdgeWarmth = { value: config.edgeWarmth };
    shader.uniforms.uEdgeCatch = { value: config.edgeCatch };
    shader.uniforms.uSpecularBoost = { value: config.specularBoost };
    shader.uniforms.uRoughnessVar = { value: config.roughnessVariation };
    shader.uniforms.uCavityDarken = { value: config.cavityDarken };

    shader.vertexShader = `
      varying vec3 vPlaWorldNormal;
      varying vec3 vPlaWorldPos;
      ${shader.vertexShader}
    `.replace(
      "#include <worldpos_vertex>",
      `#include <worldpos_vertex>
      vPlaWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
      vPlaWorldNormal = normalize((modelMatrix * vec4(objectNormal, 0.0)).xyz);`,
    );

    shader.fragmentShader = `
      uniform float uCurvatureAo;
      uniform float uEdgeWarmth;
      uniform float uEdgeCatch;
      uniform float uSpecularBoost;
      uniform float uRoughnessVar;
      uniform float uCavityDarken;
      varying vec3 vPlaWorldNormal;
      varying vec3 vPlaWorldPos;
      ${shader.fragmentShader}
    `
      .replace(
        "#include <roughnessmap_fragment>",
        `#include <roughnessmap_fragment>
        float _plaGrain = fract(sin(dot(vPlaWorldPos * 72.0, vec3(12.9898, 78.233, 45.164))) * 43758.5453);
        roughnessFactor = clamp(roughnessFactor + (_plaGrain - 0.5) * uRoughnessVar, 0.46, 0.64);`,
      )
      .replace(
        "#include <normal_fragment_maps>",
        `#include <normal_fragment_maps>
        float _plaCurv = length(fwidth(normal));
        float _plaAo = 1.0 - clamp(_plaCurv * 4.8, 0.0, 1.0) * uCurvatureAo;
        float _plaUp = max(0.0, dot(normalize(vPlaWorldNormal), vec3(0.0, 1.0, 0.0)));
        _plaAo *= 1.0 - _plaUp * 0.06 * uCurvatureAo;
        _plaAo = mix(1.0 - uCavityDarken, 1.0, _plaAo);`,
      )
      .replace(
        "#include <lights_fragment_begin>",
        `#include <lights_fragment_begin>
        diffuseColor.rgb *= _plaAo;`,
      )
      .replace(
        "#include <opaque_fragment>",
        `#include <opaque_fragment>
        vec3 _plaN = normalize(vPlaWorldNormal);
        vec3 _plaV = normalize(cameraPosition - vPlaWorldPos);
        float _plaNdv = max(dot(_plaN, _plaV), 0.0);
        float _plaFresnel = pow(1.0 - _plaNdv, 3.0);
        float _plaEdge = pow(1.0 - abs(_plaN.y), 1.8);
        float _plaSpec = pow(_plaNdv, 18.0);
        gl_FragColor.rgb += vec3(0.038, 0.039, 0.042) * _plaFresnel * uEdgeCatch;
        gl_FragColor.rgb += vec3(0.028, 0.029, 0.031) * _plaSpec * uSpecularBoost;
        gl_FragColor.rgb += vec3(0.024, 0.024, 0.025) * _plaEdge * uEdgeWarmth;
        gl_FragColor.rgb = mix(gl_FragColor.rgb, gl_FragColor.rgb * 1.025, _plaUp * 0.1);`,
      );
  };

  material.customProgramCacheKey = () => SHADER_CACHE_KEY;
  return material;
}
