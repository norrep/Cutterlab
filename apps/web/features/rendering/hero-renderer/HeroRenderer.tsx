"use client";

import { Suspense, type ReactNode } from "react";
import { HeroEnvironment } from "@/features/rendering/hero-renderer/environment/HeroEnvironment";
import { EnvironmentSupplementalLighting } from "@/features/rendering/hero-renderer/environment/EnvironmentSupplementalLighting";
import {
  HERO_ENVIRONMENT_CONFIG,
  type HeroEnvironmentConfig,
} from "@/features/rendering/hero-renderer/environment/environment-config";
import { HeroMeshNormals } from "@/features/rendering/hero-renderer/mesh/HeroMeshNormals";
import {
  HERO_NORMAL_CONFIG,
  type HeroNormalConfig,
} from "@/features/rendering/hero-renderer/mesh/normal-config";
import { HeroComposer } from "@/features/rendering/hero-renderer/composer/HeroComposer";
import {
  HERO_COMPOSER_CONFIG,
  type HeroComposerConfig,
} from "@/features/rendering/hero-renderer/composer/composer-config";
import { HERO_AO_CONFIG, type HeroAoConfig } from "@/features/rendering/hero-renderer/ao/ao-config";
import { LightingRig } from "@/features/product-viewer/rigs/LightingRig";
import { DirectionalSoftShadow } from "@/features/rendering/hero-renderer/shadow/DirectionalSoftShadow";
import {
  HERO_DIRECTIONAL_SHADOW_CONFIG,
  type HeroDirectionalShadowConfig,
} from "@/features/rendering/hero-renderer/shadow/directional-shadow-config";

export interface HeroRendererProps {
  children: ReactNode;
  environment?: HeroEnvironmentConfig;
  directionalShadow?: HeroDirectionalShadowConfig;
  normals?: HeroNormalConfig;
  composer?: HeroComposerConfig;
  ao?: HeroAoConfig;
  modelReady?: boolean;
}

/**
 * Hero Product Renderer — orchestrateur de rendu produit.
 * Environment, ombre portée, normales, AgX composer, N8AO.
 */
export function HeroRenderer({
  children,
  environment = HERO_ENVIRONMENT_CONFIG,
  directionalShadow = HERO_DIRECTIONAL_SHADOW_CONFIG,
  normals = HERO_NORMAL_CONFIG,
  composer = HERO_COMPOSER_CONFIG,
  ao = HERO_AO_CONFIG,
  modelReady = false,
}: HeroRendererProps) {
  const useEnvironment = environment.enabled;

  return (
    <>
      {useEnvironment ? (
        <>
          <Suspense fallback={null}>
            <HeroEnvironment config={environment} />
          </Suspense>
          <EnvironmentSupplementalLighting />
        </>
      ) : (
        <LightingRig />
      )}
      {children}
      <HeroMeshNormals config={normals} modelReady={modelReady} />
      <DirectionalSoftShadow config={directionalShadow} modelReady={modelReady} />
      {composer.enabled ? <HeroComposer config={composer} ao={ao} /> : null}
    </>
  );
}
