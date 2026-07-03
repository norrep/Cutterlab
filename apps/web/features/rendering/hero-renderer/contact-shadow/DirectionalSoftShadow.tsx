"use client";

import { useLayoutEffect, useRef } from "react";
import type { Mesh } from "three";
import { ShadowMaterial } from "three";
import type { HeroDirectionalShadowConfig } from "@/features/rendering/hero-renderer/contact-shadow/contact-shadow-config";

interface DirectionalSoftShadowProps {
  config: HeroDirectionalShadowConfig;
  modelReady: boolean;
}

/**
 * Ombre directionnelle — catcher circulaire serré sous le modèle (pas de plan carré visible).
 * Lumière shadow-only : intensity minimale, pas d'éclairage parasite.
 */
export function DirectionalSoftShadow({ config, modelReady }: DirectionalSoftShadowProps) {
  const catcherRef = useRef<Mesh>(null);

  useLayoutEffect(() => {
    const mat = catcherRef.current?.material;
    if (mat instanceof ShadowMaterial) {
      mat.toneMapped = false;
      mat.depthWrite = false;
      mat.needsUpdate = true;
    }
  }, [config.shadowOpacity, config.shadowColor, modelReady]);

  if (!config.enabled || !modelReady) return null;

  const radius = config.catcherScale;
  const half = radius * 1.05;

  return (
    <>
      <directionalLight
        name="HeroShadowKeyLight"
        position={config.position}
        intensity={0.012}
        color="#fafaf8"
        castShadow
        shadow-mapSize={[config.mapSize, config.mapSize]}
        shadow-camera-left={-half}
        shadow-camera-right={half}
        shadow-camera-top={half}
        shadow-camera-bottom={-half}
        shadow-camera-near={0.05}
        shadow-camera-far={18}
        shadow-bias={config.bias}
        shadow-normalBias={0.01}
        shadow-radius={config.radius}
      />
      <mesh
        ref={catcherRef}
        name="HeroShadowCatcher"
        rotation={[-Math.PI / 2, 0, 0]}
        position={[config.catcherOffset[0], -0.0015, config.catcherOffset[2]]}
        receiveShadow
        renderOrder={-3}
      >
        <circleGeometry args={[radius, 48]} />
        <shadowMaterial
          transparent
          opacity={config.shadowOpacity}
          color={config.shadowColor}
          depthWrite={false}
        />
      </mesh>
    </>
  );
}
