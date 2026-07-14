import * as THREE from "three";
import { VIEWER_CUTTING_ZONE_COLOR } from "@/features/product-viewer/config/viewer-config";
import { createHeroPlaMaterial } from "@/features/rendering/hero-renderer/materials/create-hero-pla-material";
import {
  HERO_PLA_MATERIAL_CONFIG,
  type HeroPlaMaterialConfig,
} from "@/features/rendering/hero-renderer/materials/pla-material-config";

/** Glow diffus — couche fonctionnelle seule (PLA blanc = config figée). */
const CUTTING_ZONE_MATERIAL_CONFIG: HeroPlaMaterialConfig = {
  ...HERO_PLA_MATERIAL_CONFIG,
  emissiveIntensity: 0.28,
};

const CUTTING_ZONE_EMISSIVE_LIFT = new THREE.Color("#e2f545");

/** Matériau vert Cutterlab — zone de coupe (dernier mm de la lame). */
export function createCuttingZoneMaterial(): THREE.MeshStandardMaterial {
  const material = createHeroPlaMaterial(
    VIEWER_CUTTING_ZONE_COLOR,
    CUTTING_ZONE_MATERIAL_CONFIG,
  );
  material.emissive.lerp(CUTTING_ZONE_EMISSIVE_LIFT, 0.14);
  material.side = THREE.DoubleSide;
  material.polygonOffset = true;
  material.polygonOffsetFactor = -0.75;
  material.polygonOffsetUnits = -0.75;
  return material;
}
