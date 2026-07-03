import * as THREE from "three";
import { VIEWER_CUTTING_ZONE_COLOR } from "@/features/product-viewer/config/viewer-config";
import { createHeroPlaMaterial } from "@/features/rendering/hero-renderer/materials/create-hero-pla-material";
import {
  HERO_PLA_MATERIAL_CONFIG,
  type HeroPlaMaterialConfig,
} from "@/features/rendering/hero-renderer/materials/pla-material-config";

const CUTTING_ZONE_MATERIAL_CONFIG: HeroPlaMaterialConfig = {
  ...HERO_PLA_MATERIAL_CONFIG,
  emissiveIntensity: 0.22,
};

/** Matériau vert Cutterlab — zone de coupe (dernier mm de la lame). */
export function createCuttingZoneMaterial(): THREE.MeshStandardMaterial {
  const material = createHeroPlaMaterial(
    VIEWER_CUTTING_ZONE_COLOR,
    CUTTING_ZONE_MATERIAL_CONFIG,
  );
  material.side = THREE.DoubleSide;
  material.polygonOffset = true;
  material.polygonOffsetFactor = -0.75;
  material.polygonOffsetUnits = -0.75;
  return material;
}
