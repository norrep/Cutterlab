"use client";

import { useMemo } from "react";
import * as THREE from "three";
import { VIEWER_SHADOW } from "@/features/product-viewer/config/viewer-config";

function buildShadowTexture() {
  const size = 320;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");
  if (!ctx) return null;

  const { r, g, b } = VIEWER_SHADOW.color;
  const center = size / 2;
  const gradient = ctx.createRadialGradient(
    center,
    center * 0.98,
    0,
    center,
    center,
    center * 0.92,
  );
  gradient.addColorStop(0, `rgba(${r}, ${g}, ${b}, ${VIEWER_SHADOW.centerAlpha})`);
  gradient.addColorStop(0.42, `rgba(${r}, ${g}, ${b}, ${VIEWER_SHADOW.midAlpha})`);
  gradient.addColorStop(0.72, `rgba(${r}, ${g}, ${b}, ${VIEWER_SHADOW.midAlpha * 0.35})`);
  gradient.addColorStop(1, `rgba(${r}, ${g}, ${b}, 0)`);

  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, size, size);

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

/** Ombre contact chaude — ancre l'objet sans plateau ni sol visible. */
export function ShadowRig() {
  const map = useMemo(() => buildShadowTexture(), []);
  if (!map) return null;

  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.001, 0]} renderOrder={-1}>
      <circleGeometry args={[VIEWER_SHADOW.radius, 72]} />
      <meshBasicMaterial
        map={map}
        transparent
        opacity={VIEWER_SHADOW.opacity}
        depthWrite={false}
        toneMapped={false}
      />
    </mesh>
  );
}
