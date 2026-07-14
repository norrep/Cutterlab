"use client";

import { createPortal, useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
import {
  isContourPulseActivity,
  usePreviewActivity,
} from "@/features/workshop/preview-activity";
import {
  HERO_MOMENT_CUTTERLAB_LIME,
  HERO_MOMENT_EDGE_TUBE_RADIUS,
} from "@/features/workshop/hero-moment/hero-moment-config";
import {
  buildContourProfile,
  buildSharpClosedCurve,
  cuttingEdgeY,
  type ContourProfile,
} from "@/features/workshop/hero-moment/hero-moment-contour-math";
import { useHeroMoment } from "@/features/workshop/hero-moment/HeroMomentContext";

interface HeroMomentContourLineProps {
  modelReady: boolean;
  contourPoints?: string | null;
  contourViewBoxWidth?: number;
  contourViewBoxHeight?: number;
}

const CUTTING_MESH_NAMES = [
  "ProductModelCuttingEdge",
  "ProductModelMesh",
  "ProductModelHeroProduct",
  "ProductModelProduct",
  "ProductModelProductionProduct",
];
const REFINING_CONTOUR_OPACITY = 0.88;
const REFINING_PULSE_HZ = 0.7;

function findCuttingMesh(group: THREE.Object3D): THREE.Mesh | undefined {
  for (const name of CUTTING_MESH_NAMES) {
    const mesh = group.getObjectByName(name) as THREE.Mesh | undefined;
    if (mesh) return mesh;
  }
  return undefined;
}

/**
 * Arête tranchante + contour détecté — tube mesh vert Cutterlab.
 * Pulse discret pendant l'affinage N3 (hors Hero Renderer).
 */
export function HeroMomentContourLine({
  modelReady,
  contourPoints: contourPointsProp,
  contourViewBoxWidth: contourViewBoxWidthProp,
  contourViewBoxHeight: contourViewBoxHeightProp,
}: HeroMomentContourLineProps) {
  const { modelGroupRef, extrudeGroupRef } = useViewerStore();
  const {
    state,
    contourPoints: contourPointsFromContext,
    contourViewBoxWidth: contourViewBoxWidthFromContext,
    contourViewBoxHeight: contourViewBoxHeightFromContext,
  } = useHeroMoment();
  const previewActivity = usePreviewActivity();
  const contourPulse = isContourPulseActivity(previewActivity);

  const contourPoints = contourPointsProp ?? contourPointsFromContext;
  const contourViewBoxWidth = contourViewBoxWidthProp ?? contourViewBoxWidthFromContext;
  const contourViewBoxHeight = contourViewBoxHeightProp ?? contourViewBoxHeightFromContext;

  const profileRef = useRef<ContourProfile | null>(null);
  const groupRef = useRef<THREE.Group>(null);
  const materialRef = useRef<THREE.MeshBasicMaterial>(null);
  const [portalTarget, setPortalTarget] = useState<THREE.Object3D | null>(null);
  const [ringVersion, setRingVersion] = useState(0);

  useEffect(() => {
    if (!modelReady) return;

    const root = modelGroupRef.current;
    const extrude = extrudeGroupRef.current;
    if (!root || !extrude) return;

    const mesh = findCuttingMesh(extrude);
    if (!mesh) return;

    profileRef.current = buildContourProfile(mesh, contourPoints, {
      width: contourViewBoxWidth,
      height: contourViewBoxHeight,
    });
    setPortalTarget(root);
    setRingVersion((version) => version + 1);
  }, [
    contourPoints,
    contourViewBoxWidth,
    contourViewBoxHeight,
    modelReady,
    modelGroupRef,
    extrudeGroupRef,
  ]);

  const edgeCurve = useMemo(() => {
    const profile = profileRef.current;
    if (!profile || profile.xzRing.length < 3) return null;

    return buildSharpClosedCurve(profile.xzRing);
  }, [ringVersion]);

  const tubularSegments = useMemo(() => {
    const count = profileRef.current?.xzRing.length ?? 0;
    return Math.max(64, count * 10);
  }, [ringVersion]);

  const heroPresentationVisible =
    state.extrudeT <= 0.02 &&
    state.showDetectedContour &&
    state.contourLineOpacity > 0.01;

  const refiningOverlayVisible =
    contourPulse && state.extrudeT > 0.98 && state.interactionEnabled;

  const shouldRender =
    modelReady &&
    portalTarget != null &&
    profileRef.current != null &&
    edgeCurve != null &&
    (heroPresentationVisible || refiningOverlayVisible);

  useFrame(({ clock }) => {
    const profile = profileRef.current;
    const extrude = extrudeGroupRef.current;
    const group = groupRef.current;
    const material = materialRef.current;
    if (!profile || !extrude || !group) return;

    const pulseActive =
      contourPulse && state.extrudeT > 0.98 && state.interactionEnabled;

    const edgeY =
      pulseActive || state.extrudeT <= 0
        ? profile.minY
        : cuttingEdgeY(profile, state.extrudeT);
    const lift = pulseActive || state.extrudeT > 0 ? profile.height * 0.035 : 0;
    group.position.y = extrude.position.y + edgeY + lift;

    if (!material) return;

    const heroOpacity = state.contourLineOpacity;
    const baseOpacity = pulseActive ? REFINING_CONTOUR_OPACITY : heroOpacity;
    const wave = pulseActive
      ? 0.62 + 0.38 * (0.5 + 0.5 * Math.sin(clock.elapsedTime * Math.PI * 2 * REFINING_PULSE_HZ))
      : 1;
    material.opacity = Math.min(1, baseOpacity * wave);
  });

  if (!shouldRender) return null;

  return createPortal(
    <group ref={groupRef} renderOrder={31}>
      <mesh renderOrder={31}>
        <tubeGeometry
          args={[
            edgeCurve,
            tubularSegments,
            HERO_MOMENT_EDGE_TUBE_RADIUS,
            10,
            true,
          ]}
        />
        <meshBasicMaterial
          ref={materialRef}
          color={HERO_MOMENT_CUTTERLAB_LIME}
          toneMapped={false}
          transparent
          opacity={refiningOverlayVisible ? REFINING_CONTOUR_OPACITY : state.contourLineOpacity}
          depthTest={false}
          depthWrite={false}
        />
      </mesh>
    </group>,
    portalTarget,
  );
}
