import * as THREE from "three";
import { VIEWER_CUTTING_ZONE_COLOR } from "@/features/product-viewer/config/viewer-config";
import { createHeroPlaMaterial } from "@/features/rendering/hero-renderer/materials/create-hero-pla-material";
import {
  DEFAULT_MATERIAL_PROFILE_ID,
  getMaterialProfile,
} from "@/features/rendering/hero-renderer/materials/material-profiles";

const STATIC_FUNCTIONAL_BAND_SHADER_KEY = "static-production-functional-band-v1";

export interface StaticProductionMaterialOptions {
  color?: string;
  functionalColor?: string;
  functionalBandStart?: number;
  functionalBandEnd?: number;
  /** Dev-only — masque diagnostic lame / poignée / nervures (monobloc). */
  diagnosticRegionMask?: {
    bandStart: number;
    bandEnd: number;
    handleMaxY: number;
    ribMinY: number;
    ribMaxY: number;
  };
}

/**
 * Matériau Atelier — mesh production B3 monobloc.
 * DoubleSide : évite le masquage des nervures / parois fines après normalisation Y-up.
 */
export function createStaticProductionMaterial(
  options: StaticProductionMaterialOptions = {},
): THREE.MeshStandardMaterial {
  const profile = getMaterialProfile(DEFAULT_MATERIAL_PROFILE_ID);
  const material = createHeroPlaMaterial(options.color ?? profile.color);
  const functionalBandEnabled =
    options.functionalBandStart != null && options.functionalBandEnd != null;
  const diagnosticEnabled = options.diagnosticRegionMask != null;
  const uniforms = {
    uFunctionalBandEnabled: { value: functionalBandEnabled && !diagnosticEnabled ? 1 : 0 },
    uFunctionalBandStart: { value: options.functionalBandStart ?? 0 },
    uFunctionalBandEnd: { value: options.functionalBandEnd ?? 0 },
    uFunctionalBandColor: {
      value: new THREE.Color(options.functionalColor ?? VIEWER_CUTTING_ZONE_COLOR),
    },
    uDiagnosticEnabled: { value: diagnosticEnabled ? 1 : 0 },
    uDiagBandStart: { value: options.diagnosticRegionMask?.bandStart ?? 0 },
    uDiagBandEnd: { value: options.diagnosticRegionMask?.bandEnd ?? 0 },
    uDiagHandleMaxY: { value: options.diagnosticRegionMask?.handleMaxY ?? 0 },
    uDiagRibMinY: { value: options.diagnosticRegionMask?.ribMinY ?? 0 },
    uDiagRibMaxY: { value: options.diagnosticRegionMask?.ribMaxY ?? 0 },
    uDiagCuttingColor: { value: new THREE.Color("#c5ef00") },
    uDiagBladeColor: { value: new THREE.Color("#f5f5f0") },
    uDiagHandleColor: { value: new THREE.Color("#ef4444") },
    uDiagRibColor: { value: new THREE.Color("#3b82f6") },
    uFunctionalBandMix: { value: 1 },
  };
  const compilePlaShader = material.onBeforeCompile;

  material.side = THREE.DoubleSide;
  material.userData.functionalBandUniforms = uniforms;
  material.onBeforeCompile = (shader, renderer) => {
    Object.assign(shader.uniforms, uniforms);

    shader.vertexShader = `
      varying float vFunctionalBandAxis;
      ${shader.vertexShader}
    `.replace(
      "#include <begin_vertex>",
      `#include <begin_vertex>
      vFunctionalBandAxis = position.y;`,
    );

    shader.fragmentShader = `
      uniform float uFunctionalBandEnabled;
      uniform float uFunctionalBandStart;
      uniform float uFunctionalBandEnd;
      uniform vec3 uFunctionalBandColor;
      uniform float uFunctionalBandMix;
      uniform float uDiagnosticEnabled;
      uniform float uDiagBandStart;
      uniform float uDiagBandEnd;
      uniform float uDiagHandleMaxY;
      uniform float uDiagRibMinY;
      uniform float uDiagRibMaxY;
      uniform vec3 uDiagCuttingColor;
      uniform vec3 uDiagBladeColor;
      uniform vec3 uDiagHandleColor;
      uniform vec3 uDiagRibColor;
      varying float vFunctionalBandAxis;
      ${shader.fragmentShader}
    `.replace(
      "#include <color_fragment>",
      `#include <color_fragment>
      if (uDiagnosticEnabled > 0.5) {
        float y = vFunctionalBandAxis;
        if (y >= uDiagBandStart && y <= uDiagBandEnd) {
          diffuseColor.rgb = uDiagCuttingColor;
        } else if (y > uDiagBandEnd) {
          diffuseColor.rgb = uDiagBladeColor;
        } else if (y >= uDiagRibMinY && y < uDiagBandStart) {
          diffuseColor.rgb = uDiagRibColor;
        } else if (y < uDiagRibMinY) {
          diffuseColor.rgb = uDiagHandleColor;
        }
      } else {
        float functionalBandMask = uFunctionalBandEnabled
          * step(uFunctionalBandStart, vFunctionalBandAxis)
          * step(vFunctionalBandAxis, uFunctionalBandEnd)
          * uFunctionalBandMix;
        diffuseColor.rgb = mix(diffuseColor.rgb, uFunctionalBandColor, functionalBandMask);
      }`,
    );
    compilePlaShader(shader, renderer);
  };
  material.customProgramCacheKey = () =>
    `${STATIC_FUNCTIONAL_BAND_SHADER_KEY}:${functionalBandEnabled ? "band" : "plain"}:${diagnosticEnabled ? "diag" : "off"}`;
  return material;
}

export function updateStaticProductionMaterialUniforms(
  material: THREE.MeshStandardMaterial,
  values: { functionalBandMix?: number },
): void {
  const uniforms = material.userData.functionalBandUniforms as
    | Record<string, { value: number }>
    | undefined;
  if (!uniforms) return;
  if (values.functionalBandMix != null && uniforms.uFunctionalBandMix) {
    uniforms.uFunctionalBandMix.value = values.functionalBandMix;
  }
}

export function createStandardRawProductionMaterial(color?: string): THREE.MeshStandardMaterial {
  const profile = getMaterialProfile(DEFAULT_MATERIAL_PROFILE_ID);
  return new THREE.MeshStandardMaterial({
    color: color ?? profile.color,
    roughness: 0.82,
    metalness: 0.04,
    side: THREE.DoubleSide,
    flatShading: false,
  });
}
