/**
 * @deprecated Migré vers @/features/rendering/hero-renderer/materials/
 */
export { createHeroPlaMaterial as createProductMaterial } from "@/features/rendering/hero-renderer/materials/create-hero-pla-material";
export {
  DEFAULT_MATERIAL_PROFILE_ID,
  getMaterialProfile,
  MATERIAL_PROFILES,
} from "@/features/rendering/hero-renderer/materials/material-profiles";

import {
  DEFAULT_MATERIAL_PROFILE_ID,
  getMaterialProfile,
} from "@/features/rendering/hero-renderer/materials/material-profiles";

/** @deprecated Préférer getMaterialProfile(). */
export const PRODUCT_MATERIAL = getMaterialProfile(DEFAULT_MATERIAL_PROFILE_ID);
