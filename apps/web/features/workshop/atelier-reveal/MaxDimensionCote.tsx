"use client";

import { useEffect, useMemo, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";
import { ATELIER_REVEAL_CONFIG } from "@/features/workshop/atelier-reveal/atelier-reveal-config";
import { ATELIER_REVEAL_THEME } from "@/features/workshop/atelier-reveal/atelier-reveal-theme";
import { screenPixelsToWorldUnits, worldUnitsPerScreenPixel } from "@/features/workshop/atelier-reveal/compute-screen-space-scale";
import { CONTEXTUAL_MEASURE_CONFIG } from "@/features/workshop/contextual-measure/contextual-measure-config";
import type { MaxDimensionCoteLayout } from "@/features/workshop/atelier-reveal/build-max-dimension-cote";

const _labelTextureCache = new Map<
  string,
  { texture: THREE.CanvasTexture; widthPx: number; heightPx: number }
>();
const _center = new THREE.Vector3();
const _partialA = new THREE.Vector3();
const _partialB = new THREE.Vector3();
const _worldPoint = new THREE.Vector3();
const _euler = new THREE.Euler(-Math.PI / 2, 0, 0, "YXZ");

function coteLabelTexture(
  text: string,
  color: string,
): { texture: THREE.CanvasTexture; widthPx: number; heightPx: number } | null {
  if (typeof document === "undefined") return null;

  const fontPx = ATELIER_REVEAL_CONFIG.maxDimensionCoteLabelFontPx;
  const pad = ATELIER_REVEAL_CONFIG.maxDimensionCoteLabelPaddingPx;
  const cacheKey = `${color}:${fontPx}:${text}`;
  const cached = _labelTextureCache.get(cacheKey);
  if (cached) return cached;

  const measureCanvas = document.createElement("canvas");
  const measureCtx = measureCanvas.getContext("2d");
  if (!measureCtx) return null;

  measureCtx.font = `600 ${fontPx}px Inter, ui-sans-serif, system-ui, sans-serif`;
  const textWidth = Math.ceil(measureCtx.measureText(text).width);
  const widthPx = fontPx + pad * 2;
  const heightPx = textWidth + pad * 2;

  const canvas = document.createElement("canvas");
  canvas.width = widthPx;
  canvas.height = heightPx;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.save();
    ctx.translate(canvas.width / 2, canvas.height / 2);
    ctx.rotate(Math.PI / 2);
    ctx.font = `600 ${fontPx}px Inter, ui-sans-serif, system-ui, sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.shadowColor = "rgba(255, 255, 255, 0.8)";
    ctx.shadowBlur = 6;
    ctx.fillStyle = color;
    ctx.fillText(text, 0, 0);
    ctx.restore();
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.needsUpdate = true;
  const entry = { texture, widthPx, heightPx };
  _labelTextureCache.set(cacheKey, entry);
  return entry;
}

function cloneLayout(cote: MaxDimensionCoteLayout): MaxDimensionCoteLayout {
  return {
    label: cote.label,
    pointA: cote.pointA.clone(),
    pointB: cote.pointB.clone(),
    labelPosition: cote.labelPosition.clone(),
  };
}

function lerpLayout(
  from: MaxDimensionCoteLayout,
  to: MaxDimensionCoteLayout,
  t: number,
): MaxDimensionCoteLayout {
  return {
    label: to.label,
    pointA: from.pointA.clone().lerp(to.pointA, t),
    pointB: from.pointB.clone().lerp(to.pointB, t),
    labelPosition: from.labelPosition.clone().lerp(to.labelPosition, t),
  };
}

function easeOutCubic(t: number): number {
  return 1 - (1 - t) ** 3;
}

function lineRotationY(pointA: THREE.Vector3, pointB: THREE.Vector3): number {
  return Math.atan2(pointB.x - pointA.x, pointB.z - pointA.z);
}

function applyWorldPoint(
  object: THREE.Object3D,
  localPoint: THREE.Vector3,
  target: THREE.Vector3,
): THREE.Vector3 {
  object.localToWorld(target.copy(localPoint));
  return target;
}

interface MaxDimensionCoteProps {
  cote: MaxDimensionCoteLayout;
  measureLabel?: string;
  opacity: number;
  feedbackOpacity: number;
  pinned: boolean;
  animationGeneration: number;
}

/** Mesure flottante — épaisseur écran constante (overlay 3D). */
export function MaxDimensionCote({
  cote,
  measureLabel,
  opacity,
  feedbackOpacity,
  pinned,
  animationGeneration,
}: MaxDimensionCoteProps) {
  const { camera, size } = useThree();
  const rootRef = useRef<THREE.Group>(null);
  const fromRef = useRef(cloneLayout(cote));
  const targetRef = useRef(cloneLayout(cote));
  const displayRef = useRef(cloneLayout(cote));
  const labelRef = useRef<THREE.Mesh>(null);
  const pointARef = useRef<THREE.Mesh>(null);
  const pointBRef = useRef<THREE.Mesh>(null);
  const lineMeshRef = useRef<THREE.Mesh>(null);
  const blendRef = useRef(1);
  const revealRef = useRef(0);
  const lastGenerationRef = useRef(animationGeneration);

  const labelText = measureLabel ?? cote.label;

  const labelAsset = useMemo(
    () =>
      coteLabelTexture(labelText, ATELIER_REVEAL_THEME.dimensionMeasureLabel),
    [labelText],
  );

  useEffect(() => {
    fromRef.current =
      blendRef.current >= 1
        ? cloneLayout(targetRef.current)
        : lerpLayout(fromRef.current, targetRef.current, blendRef.current);
    targetRef.current = cloneLayout(cote);
    blendRef.current = 0;
  }, [cote]);

  useEffect(() => {
    if (animationGeneration !== lastGenerationRef.current) {
      lastGenerationRef.current = animationGeneration;
      revealRef.current = 0;
    }
  }, [animationGeneration]);

  useFrame((_, delta) => {
    if (blendRef.current < 1) {
      blendRef.current = Math.min(
        1,
        blendRef.current + delta * ATELIER_REVEAL_CONFIG.maxDimensionCoteLerpSpeed,
      );
    }

    const blendNext = blendRef.current;
    displayRef.current =
      blendNext >= 1
        ? cote
        : lerpLayout(fromRef.current, targetRef.current, blendNext);

    if (feedbackOpacity > 0.001) {
      revealRef.current = Math.min(
        1,
        revealRef.current +
          delta / (CONTEXTUAL_MEASURE_CONFIG.revealDrawMs / 1000),
      );
    } else if (pinned) {
      revealRef.current = 1;
    } else {
      revealRef.current = 0;
    }

    const reveal = revealRef.current;
    const staticPinned = pinned && feedbackOpacity <= 0.001;
    const pointsLead = CONTEXTUAL_MEASURE_CONFIG.revealPointsLead;
    const pointReveal = staticPinned ? 1 : Math.min(1, reveal / pointsLead);
    const lineReveal = staticPinned
      ? 1
      : Math.max(0, (reveal - pointsLead * 0.35) / (1 - pointsLead * 0.35));
    const labelReveal = staticPinned ? 1 : Math.min(1, reveal / 0.45);

    const pointOpacity =
      opacity * ATELIER_REVEAL_CONFIG.attachedMeasurePointOpacity * pointReveal;
    const lineOpacity =
      opacity * ATELIER_REVEAL_CONFIG.maxDimensionCoteLineOpacity * lineReveal;
    const labelOpacity =
      opacity * ATELIER_REVEAL_CONFIG.maxDimensionCoteLabelOpacity * labelReveal;

    const display = displayRef.current;
    _center.copy(display.pointA).lerp(display.pointB, 0.5);
    const eased = easeOutCubic(lineReveal);
    _partialA.copy(_center).lerp(display.pointA, eased);
    _partialB.copy(_center).lerp(display.pointB, eased);

    const root = rootRef.current;
    const viewportHeight = size.height;
    if (root) {
      root.parent?.updateMatrixWorld(true);
      root.updateWorldMatrix(true, true);
    }

    const lineMesh = lineMeshRef.current;
    if (lineMesh && root) {
      const length = _partialA.distanceTo(_partialB);
      if (length > 0.0001 && lineOpacity > 0.001 && lineReveal > 0.001) {
        _center.copy(_partialA).lerp(_partialB, 0.5);
        lineMesh.position.copy(_center);
        lineMesh.rotation.set(0, lineRotationY(_partialA, _partialB), 0);
        applyWorldPoint(root, _center, _worldPoint);
        const thicknessWorld = screenPixelsToWorldUnits(
          ATELIER_REVEAL_CONFIG.maxDimensionCoteLineWidthPx,
          camera,
          _worldPoint,
          viewportHeight,
        );
        lineMesh.scale.set(thicknessWorld, 1, length);
        lineMesh.visible = true;
      } else {
        lineMesh.visible = false;
      }

      const lineMaterial = lineMesh.material as THREE.MeshBasicMaterial;
      lineMaterial.opacity = lineOpacity;
    }

    const pointAMesh = pointARef.current;
    if (pointAMesh && root) {
      pointAMesh.position.copy(display.pointA);
      applyWorldPoint(root, display.pointA, _worldPoint);
      const diameter = screenPixelsToWorldUnits(
        ATELIER_REVEAL_CONFIG.attachedMeasurePointSizePx,
        camera,
        _worldPoint,
        viewportHeight,
      );
      pointAMesh.scale.setScalar(diameter);
      const pointAMaterial = pointAMesh.material as THREE.MeshBasicMaterial;
      pointAMesh.visible = pointOpacity > 0.001;
      pointAMaterial.opacity = pointOpacity;
    }

    const pointBMesh = pointBRef.current;
    if (pointBMesh && root) {
      pointBMesh.position.copy(display.pointB);
      applyWorldPoint(root, display.pointB, _worldPoint);
      const diameter = screenPixelsToWorldUnits(
        ATELIER_REVEAL_CONFIG.attachedMeasurePointSizePx,
        camera,
        _worldPoint,
        viewportHeight,
      );
      pointBMesh.scale.setScalar(diameter);
      const pointBMaterial = pointBMesh.material as THREE.MeshBasicMaterial;
      pointBMesh.visible = pointOpacity > 0.001;
      pointBMaterial.opacity = pointOpacity;
    }

    const labelMesh = labelRef.current;
    if (labelMesh && root && labelAsset) {
      const dirX = display.pointB.x - display.pointA.x;
      const dirZ = display.pointB.z - display.pointA.z;
      const dirLen = Math.hypot(dirX, dirZ) || 1;
      const perpX = -dirZ / dirLen;
      const perpZ = dirX / dirLen;

      _center.copy(display.labelPosition);
      root.localToWorld(_center);
      const worldPerPx = worldUnitsPerScreenPixel(
        camera,
        _center,
        viewportHeight,
      );
      const offsetPx =
        ATELIER_REVEAL_CONFIG.maxDimensionCoteLineWidthPx / 2 +
        labelAsset.widthPx / 2 +
        ATELIER_REVEAL_CONFIG.maxDimensionCoteLabelGapPx;
      const offsetWorld = offsetPx * worldPerPx;

      labelMesh.position.copy(display.labelPosition);
      labelMesh.position.x += perpX * offsetWorld;
      labelMesh.position.z += perpZ * offsetWorld;
      _euler.set(-Math.PI / 2, lineRotationY(display.pointA, display.pointB), 0);
      labelMesh.rotation.copy(_euler);
      labelMesh.updateWorldMatrix(true, false);
      labelMesh.getWorldPosition(_worldPoint);
      const labelWorldPerPx = worldUnitsPerScreenPixel(
        camera,
        _worldPoint,
        viewportHeight,
      );
      labelMesh.scale.set(
        labelAsset.widthPx * labelWorldPerPx,
        labelAsset.heightPx * labelWorldPerPx,
        1,
      );
      labelMesh.visible = labelOpacity > 0.001;
      const labelMaterial = labelMesh.material as THREE.MeshBasicMaterial;
      labelMaterial.opacity = labelOpacity;
    }
  });

  if (opacity <= 0.001) return null;

  return (
    <group ref={rootRef} name="MaxDimensionCote" renderOrder={10}>
      <mesh ref={lineMeshRef} renderOrder={10} visible={false}>
        <boxGeometry args={[1, 0.00005, 1]} />
        <meshBasicMaterial
          color={ATELIER_REVEAL_THEME.dimensionMeasureLine}
          transparent
          opacity={0}
          depthWrite={false}
          depthTest={false}
          toneMapped={false}
        />
      </mesh>
      <mesh ref={pointARef} renderOrder={10} visible={false}>
        <sphereGeometry args={[0.5, 12, 12]} />
        <meshBasicMaterial
          color={ATELIER_REVEAL_THEME.dimensionMeasureLine}
          transparent
          opacity={0}
          depthWrite={false}
          depthTest={false}
          toneMapped={false}
        />
      </mesh>
      <mesh ref={pointBRef} renderOrder={10} visible={false}>
        <sphereGeometry args={[0.5, 12, 12]} />
        <meshBasicMaterial
          color={ATELIER_REVEAL_THEME.dimensionMeasureLine}
          transparent
          opacity={0}
          depthWrite={false}
          depthTest={false}
          toneMapped={false}
        />
      </mesh>
      {labelAsset ? (
        <mesh ref={labelRef} renderOrder={10} visible={false}>
          <planeGeometry args={[1, 1]} />
          <meshBasicMaterial
            map={labelAsset.texture}
            transparent
            opacity={0}
            side={THREE.DoubleSide}
            depthWrite={false}
            depthTest={false}
            toneMapped={false}
          />
        </mesh>
      ) : null}
    </group>
  );
}
