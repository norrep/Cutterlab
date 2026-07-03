"use client";

import { useLayoutEffect, useRef } from "react";
import { ContactShadows } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";
import type { Group } from "three";
import { Mesh, MeshBasicMaterial } from "three";
import type { HeroContactLayerConfig } from "@/features/rendering/hero-renderer/contact-shadow/contact-shadow-config";

interface ContactShadowLayerProps {
  config: HeroContactLayerConfig;
  frames: number;
  modelReady: boolean;
}

/** ContactShadows léger — densité au sol, toneMapped off. */
export function ContactShadowLayer({ config, frames, modelReady }: ContactShadowLayerProps) {
  const groupRef = useRef<Group>(null);
  const materialPatched = useRef(false);

  const patchShadowMaterial = () => {
    const group = groupRef.current;
    if (!group) return false;
    let found = false;
    group.traverse((child) => {
      if (child instanceof Mesh && child.material instanceof MeshBasicMaterial) {
        child.material.toneMapped = false;
        child.material.polygonOffset = true;
        child.material.polygonOffsetFactor = -1;
        child.material.polygonOffsetUnits = -1;
        child.material.needsUpdate = true;
        found = true;
      }
    });
    return found;
  };

  useLayoutEffect(() => {
    if (patchShadowMaterial()) materialPatched.current = true;
  }, [config.opacity, config.blur, config.color, modelReady]);

  useFrame(() => {
    if (materialPatched.current) return;
    if (patchShadowMaterial()) materialPatched.current = true;
  });

  if (!modelReady) return null;

  return (
    <ContactShadows
      ref={groupRef}
      name="HeroContactShadowLayer"
      position={config.offset}
      opacity={config.opacity}
      scale={config.scale}
      blur={config.blur}
      far={config.far}
      near={config.near}
      resolution={config.resolution}
      color={config.color}
      frames={frames}
      smooth={config.smooth}
      renderOrder={-1}
    />
  );
}
