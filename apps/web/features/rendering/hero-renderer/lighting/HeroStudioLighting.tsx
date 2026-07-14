"use client";

import { HERO_STUDIO_LIGHTING } from "@/features/rendering/hero-renderer/lighting/studio-light-config";

function HeroAreaLight({
  position,
  rotation,
  width,
  height,
  intensity,
  color,
}: {
  position: readonly [number, number, number];
  rotation: readonly [number, number, number];
  width: number;
  height: number;
  intensity: number;
  color: string;
}) {
  return (
    <rectAreaLight
      position={[...position]}
      rotation={[...rotation]}
      width={width}
      height={height}
      intensity={intensity}
      color={color}
    />
  );
}

/**
 * Photo produit DA — contour de coupe d'abord, modelé diffus des parois via wallSoftbox.
 * docs/rendering/DA_PHOTO_TARGET.md
 */
export function HeroStudioLighting() {
  const {
    ambient,
    hemisphere,
    keyDirection,
    cuttingEdge,
    fillDirectional,
    keySoftbox,
    wallSoftbox,
    fillPanel,
  } = HERO_STUDIO_LIGHTING;

  return (
    <>
      <ambientLight intensity={ambient.intensity} color={ambient.color} />
      <hemisphereLight args={[hemisphere.sky, hemisphere.ground, hemisphere.intensity]} />
      <directionalLight
        position={[...cuttingEdge.position]}
        intensity={cuttingEdge.intensity}
        color={cuttingEdge.color}
      />
      <directionalLight
        position={[...keyDirection.position]}
        intensity={keyDirection.intensity}
        color={keyDirection.color}
      />
      <HeroAreaLight {...wallSoftbox} />
      <HeroAreaLight {...keySoftbox} />
      <directionalLight
        position={[...fillDirectional.position]}
        intensity={fillDirectional.intensity}
        color={fillDirectional.color}
      />
      <HeroAreaLight {...fillPanel} />
    </>
  );
}
