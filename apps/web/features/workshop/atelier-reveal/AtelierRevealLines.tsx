"use client";

import { useLayoutEffect, useMemo } from "react";
import { useThree } from "@react-three/fiber";
import * as THREE from "three";
import { LineMaterial } from "three/addons/lines/LineMaterial.js";
import { LineSegments2 } from "three/addons/lines/LineSegments2.js";
import { LineSegmentsGeometry } from "three/addons/lines/LineSegmentsGeometry.js";
import { ATELIER_REVEAL_CONFIG } from "@/features/workshop/atelier-reveal/atelier-reveal-config";
import { ATELIER_REVEAL_THEME } from "@/features/workshop/atelier-reveal/atelier-reveal-theme";
import type {
  FadedLineSet,
  MetricGridLines,
} from "@/features/workshop/atelier-reveal/build-metric-grid-lines";
import type { MetricGridLabelLayout } from "@/features/workshop/atelier-reveal/build-metric-grid-labels";

const _labelTextureCache = new Map<string, THREE.CanvasTexture>();

function gridLabelTexture(text: string, color: string): THREE.CanvasTexture | null {
  if (typeof document === "undefined") return null;

  const cacheKey = `${color}:${text}`;
  const cached = _labelTextureCache.get(cacheKey);
  if (cached) return cached;

  const canvas = document.createElement("canvas");
  canvas.width = 72;
  canvas.height = 36;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = color;
    ctx.font = '400 11px Inter, ui-sans-serif, system-ui, sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, canvas.width / 2, canvas.height / 2);
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.needsUpdate = true;
  _labelTextureCache.set(cacheKey, texture);
  return texture;
}

interface GridLabelMeshProps {
  x: number;
  z: number;
  tableY: number;
  text: string;
  color: string;
  width: number;
  height: number;
  opacity: number;
}

function GridLabelMesh({
  x,
  z,
  tableY,
  text,
  color,
  width,
  height,
  opacity,
}: GridLabelMeshProps) {
  const texture = useMemo(() => gridLabelTexture(text, color), [color, text]);

  if (opacity <= 0.001 || !texture) return null;

  return (
    <mesh
      position={[x, tableY + 0.00008, z]}
      rotation={[-Math.PI / 2, 0, 0]}
      renderOrder={0}
    >
      <planeGeometry args={[width, height]} />
      <meshBasicMaterial
        map={texture}
        transparent
        opacity={opacity}
        depthWrite={false}
        depthTest
        toneMapped={false}
      />
    </mesh>
  );
}

interface MetricGridLineSegmentsProps {
  lines: FadedLineSet;
  color: string;
  opacity: number;
  lineWidth: number;
  renderOrder?: number;
}

function MetricGridLineSegments({
  lines,
  color,
  opacity,
  lineWidth,
  renderOrder = -1,
}: MetricGridLineSegmentsProps) {
  const { size } = useThree();

  const segments = useMemo(() => {
    const geometry = new LineSegmentsGeometry();
    geometry.setPositions(lines.positions);

    const material = new LineMaterial({
      color: new THREE.Color(color),
      linewidth: lineWidth,
      transparent: true,
      opacity: 1,
      depthWrite: false,
      depthTest: true,
      toneMapped: false,
      resolution: new THREE.Vector2(1, 1),
    });

    const object = new LineSegments2(geometry, material);
    object.renderOrder = renderOrder;
    return object;
  }, [color, lineWidth, lines.positions, renderOrder]);

  useLayoutEffect(() => {
    const material = segments.material as LineMaterial;
    material.opacity = opacity;
    material.resolution.set(size.width, size.height);
    material.needsUpdate = true;
  }, [opacity, segments, size.height, size.width]);

  if (opacity <= 0.0005 || lines.positions.length === 0) return null;

  return <primitive object={segments} />;
}

interface AtelierMetricGridProps {
  lines: MetricGridLines;
  level: number;
}

/** Plateau — grille métrique 10 mm, lisible en preview, sans cote. */
export function AtelierMetricGrid({ lines, level }: AtelierMetricGridProps) {
  const minorOpacity = level * ATELIER_REVEAL_CONFIG.gridMinorOpacity;
  const majorOpacity = level * ATELIER_REVEAL_CONFIG.gridMajorOpacity;
  const superOpacity = level * ATELIER_REVEAL_CONFIG.gridSuperOpacity;

  if (level <= 0.001) return null;

  return (
    <group name="AtelierMetricGrid" renderOrder={-1}>
      <MetricGridLineSegments
        lines={lines.minor}
        color={ATELIER_REVEAL_THEME.gridMinor}
        opacity={minorOpacity}
        lineWidth={ATELIER_REVEAL_CONFIG.gridMinorLineWidth}
        renderOrder={-1}
      />
      <MetricGridLineSegments
        lines={lines.major}
        color={ATELIER_REVEAL_THEME.gridMajor}
        opacity={majorOpacity}
        lineWidth={ATELIER_REVEAL_CONFIG.gridMajorLineWidth}
        renderOrder={-1}
      />
      <MetricGridLineSegments
        lines={lines.superMajor}
        color={ATELIER_REVEAL_THEME.gridSuper}
        opacity={superOpacity}
        lineWidth={ATELIER_REVEAL_CONFIG.gridSuperLineWidth}
        renderOrder={-1}
      />
    </group>
  );
}

interface AtelierMetricGridLabelsProps {
  layout: MetricGridLabelLayout;
  unitsPerMm: number;
  level: number;
  tableY: number;
}

/** Repères 50 / 100 / 150… — imprimés sur le tapis, hors objet. */
export function AtelierMetricGridLabels({
  layout,
  unitsPerMm,
  level,
  tableY,
}: AtelierMetricGridLabelsProps) {
  const opacity = level * ATELIER_REVEAL_CONFIG.gridLabelOpacity;
  const labelWorld = ATELIER_REVEAL_CONFIG.gridLabelSizeMm * unitsPerMm;
  const labelWidth = labelWorld * 1.35;
  const labelHeight = labelWorld * 0.72;

  if (level <= 0.001 || opacity <= 0.001) return null;

  return (
    <group name="AtelierMetricGridLabels" renderOrder={0}>
      {layout.labels.map((label) => (
        <GridLabelMesh
          key={`${label.x}-${label.z}-${label.text}`}
          x={label.x}
          z={label.z}
          tableY={tableY}
          text={label.text}
          color={ATELIER_REVEAL_THEME.gridMajor}
          width={labelWidth}
          height={labelHeight}
          opacity={opacity}
        />
      ))}
    </group>
  );
}
