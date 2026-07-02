"use client";

import { useMemo } from "react";
import * as THREE from "three";
import { VIEWER_BACKDROP } from "@/features/product-viewer/config/viewer-config";

function buildBackdropTexture() {
  const size = 512;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");
  if (!ctx) return null;

  const center = size / 2;
  const gradient = ctx.createRadialGradient(center, center * 0.92, 0, center, center, center * 1.05);
  gradient.addColorStop(VIEWER_BACKDROP.stops[0], VIEWER_BACKDROP.center);
  gradient.addColorStop(VIEWER_BACKDROP.stops[1], VIEWER_BACKDROP.mid);
  gradient.addColorStop(VIEWER_BACKDROP.stops[2], VIEWER_BACKDROP.edge);

  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, size, size);

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

/** Fond blanc cassé — radial gradient chaud, quasi invisible. */
export function BackgroundRig() {
  const map = useMemo(() => buildBackdropTexture(), []);

  if (!map) return null;

  return (
    <mesh position={[0, 0.6, -7]} renderOrder={-2}>
      <planeGeometry args={[36, 28]} />
      <meshBasicMaterial map={map} toneMapped={false} depthWrite={false} />
    </mesh>
  );
}
