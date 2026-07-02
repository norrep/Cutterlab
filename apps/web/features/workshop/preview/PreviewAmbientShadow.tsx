"use client";

import { useMemo } from "react";
import * as THREE from "three";
import { PREVIEW_SHADOW } from "@/features/workshop/preview/preview-config";

function buildShadowTexture() {
  const size = 256;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");
  if (!ctx) return null;

  const center = size / 2;
  const gradient = ctx.createRadialGradient(center, center, 0, center, center, center);
  gradient.addColorStop(0, "rgba(52, 44, 36, 0.22)");
  gradient.addColorStop(0.42, "rgba(52, 44, 36, 0.07)");
  gradient.addColorStop(1, "rgba(52, 44, 36, 0)");

  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, size, size);

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

/** Halo d'ombre sous l'objet — volume sans support visible. */
export function PreviewAmbientShadow() {
  const map = useMemo(() => buildShadowTexture(), []);

  if (!map) return null;

  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.001, 0]} renderOrder={-1}>
      <circleGeometry args={[PREVIEW_SHADOW.radius, 72]} />
      <meshBasicMaterial
        map={map}
        transparent
        opacity={PREVIEW_SHADOW.opacity}
        depthWrite={false}
        toneMapped={false}
      />
    </mesh>
  );
}
