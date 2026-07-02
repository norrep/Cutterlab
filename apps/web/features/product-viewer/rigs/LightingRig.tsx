"use client";

import { useRenderPreset } from "@/features/product-viewer/state/render-preset-context";

/** Studio hero — key marquée, fill minimale, rim et top pour volume et arêtes. */
export function LightingRig() {
  const { lighting } = useRenderPreset();
  const { ambient, key, fill, rim, top, hemisphere } = lighting;

  return (
    <>
      <ambientLight intensity={ambient.intensity} color={ambient.color} />

      <directionalLight
        position={[...key.position]}
        intensity={key.intensity}
        color={key.color}
      />

      <directionalLight
        position={[...fill.position]}
        intensity={fill.intensity}
        color={fill.color}
      />

      <directionalLight
        position={[...rim.position]}
        intensity={rim.intensity}
        color={rim.color}
      />

      <directionalLight
        position={[...top.position]}
        intensity={top.intensity}
        color={top.color}
      />

      <hemisphereLight
        args={[hemisphere.sky, hemisphere.ground, hemisphere.intensity]}
      />
    </>
  );
}
