import * as THREE from "three";
import { createHeroPlaMaterial } from "@/features/rendering/hero-renderer/materials/create-hero-pla-material";
import {
  DEFAULT_MATERIAL_PROFILE_ID,
  getMaterialProfile,
} from "@/features/rendering/hero-renderer/materials/material-profiles";

/**
 * Matériau Atelier — mesh production B3 monobloc.
 * DoubleSide : évite le masquage des nervures / parois fines après normalisation Y-up.
 */
export function createStaticProductionMaterial(color?: string): THREE.MeshStandardMaterial {
  const profile = getMaterialProfile(DEFAULT_MATERIAL_PROFILE_ID);
  const material = createHeroPlaMaterial(color ?? profile.color);
  material.side = THREE.DoubleSide;
  return material;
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
