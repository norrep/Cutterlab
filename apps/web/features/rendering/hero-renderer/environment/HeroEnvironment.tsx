"use client";

import { Environment } from "@react-three/drei";
import type { HeroEnvironmentConfig } from "@/features/rendering/hero-renderer/environment/environment-config";

interface HeroEnvironmentProps {
  config: HeroEnvironmentConfig;
}

/**
 * Image-Based Lighting studio neutre — reflets et volume sans fond 3D.
 * background={false} : le fond reste le gradient CSS Cutterlab.
 */
export function HeroEnvironment({ config }: HeroEnvironmentProps) {
  if (!config.enabled) return null;

  return (
    <Environment
      files={config.hdriFile}
      environmentIntensity={config.environmentIntensity}
      resolution={config.resolution}
      background={false}
    />
  );
}
