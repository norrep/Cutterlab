"use client";

import type * as THREE from "three";
import { createHeroPlaMaterial } from "@/features/rendering/hero-renderer/materials/create-hero-pla-material";
import {
  DEFAULT_MATERIAL_PROFILE_ID,
  getMaterialProfile,
} from "@/features/rendering/hero-renderer/materials/material-profiles";
import { useHeroMaterial } from "@/features/rendering/hero-renderer/materials/use-hero-material";

export { useHeroMaterial as useProductMaterial };

/** @deprecated Préférer createHeroPlaMaterial(profile.color). */
export function createProductMaterial(color?: string): THREE.MeshStandardMaterial {
  const profile = getMaterialProfile(DEFAULT_MATERIAL_PROFILE_ID);
  return createHeroPlaMaterial(color ?? profile.color);
}

/** @deprecated Préférer MATERIAL_PROFILES. */
export const PRODUCT_MATERIAL = getMaterialProfile(DEFAULT_MATERIAL_PROFILE_ID);
