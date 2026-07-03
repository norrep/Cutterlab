"use client";

import { useMemo } from "react";
import type * as THREE from "three";
import { createHeroPlaMaterial } from "@/features/rendering/hero-renderer/materials/create-hero-pla-material";
import { useMaterialProfile } from "@/features/rendering/hero-renderer/materials/material-profile-context";

/** Matériau PLA hero — couleur du profil métier, shader unique stabilisé. */
export function useHeroMaterial(): THREE.MeshStandardMaterial {
  const { color } = useMaterialProfile();
  return useMemo(() => createHeroPlaMaterial(color), [color]);
}
