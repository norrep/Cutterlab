"use client";

import { useEffect, useMemo } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { FXAAPass } from "three/addons/postprocessing/FXAAPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { LinearRenderPass } from "@/features/rendering/hero-renderer/composer/linear-render-pass";
import type { HeroComposerConfig } from "@/features/rendering/hero-renderer/composer/composer-config";
import type { HeroAoConfig } from "@/features/rendering/hero-renderer/ao/ao-config";
import { applyHeroAoConfig } from "@/features/rendering/hero-renderer/ao/apply-hero-ao-config";
import { HeroN8AOPass } from "@/features/rendering/hero-renderer/ao/hero-n8ao-pass";
import {
  isHeroAoEnabledForTier,
  isHeroFxaaEnabledForTier,
  useHeroQualityTier,
} from "@/features/rendering/hero-renderer/quality/use-hero-quality-tier";

interface HeroComposerProps {
  config: HeroComposerConfig;
  ao: HeroAoConfig;
}

function isHeroAoCaptureDisabled(): boolean {
  if (typeof window === "undefined") return false;
  return new URLSearchParams(window.location.search).get("heroAo") === "0";
}

/**
 * EffectComposer — N8AO → FXAA (desktop) → AgX OutputPass (dernier).
 * OutputPass doit rester en fin de chaîne (color management Three.js r185).
 */
export function HeroComposer({ config, ao }: HeroComposerProps) {
  const { gl, scene, camera, size } = useThree();
  const tier = useHeroQualityTier();
  const aoActive =
    isHeroAoEnabledForTier(ao.enabled, ao.autoTier, tier) && !isHeroAoCaptureDisabled();
  const fxaaActive = isHeroFxaaEnabledForTier(config.fxaa.enabled, config.fxaa.autoTier, tier);

  const composer = useMemo(() => {
    const instance = new EffectComposer(gl);
    if (aoActive) {
      const n8aoPass = new HeroN8AOPass(scene, camera, size.width, size.height);
      applyHeroAoConfig(n8aoPass, ao);
      instance.addPass(n8aoPass);
    } else {
      instance.addPass(new LinearRenderPass(scene, camera));
    }
    if (fxaaActive) {
      instance.addPass(new FXAAPass());
    }
    instance.addPass(new OutputPass());
    const pixelRatio = gl.getPixelRatio();
    instance.setPixelRatio(pixelRatio);
    instance.setSize(size.width, size.height);
    return instance;
  }, [
    gl,
    scene,
    camera,
    aoActive,
    fxaaActive,
    ao.aoRadius,
    ao.color,
    ao.distanceFalloff,
    ao.halfRes,
    ao.intensity,
    ao.qualityMode,
    size.width,
    size.height,
  ]);

  useEffect(() => {
    const pixelRatio = gl.getPixelRatio();
    composer.setPixelRatio(pixelRatio);
    composer.setSize(size.width, size.height);
  }, [composer, gl, size]);

  useFrame((_state, delta) => {
    if (!config.enabled) return;
    composer.render(delta);
  }, 1);

  useEffect(() => {
    return () => {
      composer.dispose();
    };
  }, [composer]);

  return null;
}
