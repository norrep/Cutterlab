import * as THREE from "three";

/**
 * Identité visuelle du ProductViewer — modifier ce fichier pour changer tout le rendu.
 * PLA premium : ivoire chaud, mat satiné, légère profondeur sans brillance.
 */
export const PRODUCT_MATERIAL = {
  color: "#f8f0e3",
  roughness: 0.62,
  metalness: 0,
  emissive: "#fff4e8",
  emissiveIntensity: 0.016,
  curvatureAo: 0.14,
  edgeWarmth: 0.038,
  roughnessVariation: 0.06,
} as const;

const SHADER_CACHE_KEY = "product-viewer-pla-v1";

export function createProductMaterial(): THREE.MeshStandardMaterial {
  const material = new THREE.MeshStandardMaterial({
    color: PRODUCT_MATERIAL.color,
    roughness: PRODUCT_MATERIAL.roughness,
    metalness: PRODUCT_MATERIAL.metalness,
    emissive: PRODUCT_MATERIAL.emissive,
    emissiveIntensity: PRODUCT_MATERIAL.emissiveIntensity,
    flatShading: false,
  });

  material.onBeforeCompile = (shader) => {
    shader.uniforms.uCurvatureAo = { value: PRODUCT_MATERIAL.curvatureAo };
    shader.uniforms.uEdgeWarmth = { value: PRODUCT_MATERIAL.edgeWarmth };
    shader.uniforms.uRoughnessVar = { value: PRODUCT_MATERIAL.roughnessVariation };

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
      uniform float uRoughnessVar;
      varying vec3 vPlaWorldNormal;
      varying vec3 vPlaWorldPos;
      ${shader.fragmentShader}
    `
      .replace(
        "#include <roughnessmap_fragment>",
        `#include <roughnessmap_fragment>
        float _plaGrain = fract(sin(dot(vPlaWorldPos * 80.0, vec3(12.9898, 78.233, 45.164))) * 43758.5453);
        roughnessFactor = clamp(roughnessFactor + (_plaGrain - 0.5) * uRoughnessVar, 0.52, 0.72);`,
      )
      .replace(
        "#include <normal_fragment_maps>",
        `#include <normal_fragment_maps>
        float _plaCurv = length(fwidth(normal));
        float _plaAo = 1.0 - clamp(_plaCurv * 3.8, 0.0, 1.0) * uCurvatureAo;
        _plaAo *= 1.0 - max(0.0, dot(normalize(vPlaWorldNormal), vec3(0.0, 1.0, 0.0))) * 0.06 * uCurvatureAo;`,
      )
      .replace(
        "#include <lights_fragment_begin>",
        `#include <lights_fragment_begin>
        diffuseColor.rgb *= _plaAo;`,
      )
      .replace(
        "#include <opaque_fragment>",
        `#include <opaque_fragment>
        float _plaEdge = pow(1.0 - abs(normalize(vPlaWorldNormal).y), 2.2);
        gl_FragColor.rgb += vec3(0.035, 0.022, 0.008) * _plaEdge * uEdgeWarmth;`,
      );
  };

  material.customProgramCacheKey = () => SHADER_CACHE_KEY;
  return material;
}
