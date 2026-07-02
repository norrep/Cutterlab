"use client";

import { useMemo } from "react";
import * as THREE from "three";
import { useRenderPreset } from "@/features/product-viewer/state/render-preset-context";

function buildShadowTexture(shadow: {
  centerAlpha: number;
  midAlpha: number;
  color: { r: number; g: number; b: number };
}) {
  const size = 512;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");
  if (!ctx) return null;

  const { r, g, b } = shadow.color;
  const center = size / 2;
  const gradient = ctx.createRadialGradient(
    center,
    center * 0.98,
    0,
    center,
    center,
    center * 0.9,
  );
  gradient.addColorStop(0, `rgba(${r}, ${g}, ${b}, ${shadow.centerAlpha})`);
  gradient.addColorStop(0.22, `rgba(${r}, ${g}, ${b}, ${shadow.midAlpha})`);
  gradient.addColorStop(0.48, `rgba(${r}, ${g}, ${b}, ${shadow.midAlpha * 0.42})`);
  gradient.addColorStop(0.72, `rgba(${r}, ${g}, ${b}, ${shadow.midAlpha * 0.1})`);
  gradient.addColorStop(1, `rgba(${r}, ${g}, ${b}, 0)`);

  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, size, size);

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

/** Ombre contact hero — ancre l'objet sans plateau visible. */
export function ShadowRig() {
  const { shadow } = useRenderPreset();
  const map = useMemo(() => buildShadowTexture(shadow), [shadow]);

  if (!map) return null;

  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.001, 0]} renderOrder={-1}>
      <circleGeometry args={[shadow.radius, 96]} />
      <meshBasicMaterial
        map={map}
        transparent
        opacity={shadow.opacity}
        depthWrite={false}
        toneMapped={false}
      />
    </mesh>
  );
}
