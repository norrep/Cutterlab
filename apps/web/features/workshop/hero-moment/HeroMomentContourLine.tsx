"use client";

import { createPortal, useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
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
}

const CUTTING_MESH_NAMES = ["ProductModelCuttingEdge", "ProductModelMesh"];

function findCuttingMesh(group: THREE.Object3D): THREE.Mesh | undefined {
  for (const name of CUTTING_MESH_NAMES) {
    const mesh = group.getObjectByName(name) as THREE.Mesh | undefined;
    if (mesh) return mesh;
  }
  return undefined;
}

/**
 * Arête tranchante + contour détecté — tube mesh vert Cutterlab.
 * (Line2 WebGL est trop fin / invisible sur la plupart des GPU Windows.)
 */
export function HeroMomentContourLine({ modelReady }: HeroMomentContourLineProps) {
  const { modelGroupRef, extrudeGroupRef } = useViewerStore();
  const { state } = useHeroMoment();
  const profileRef = useRef<ContourProfile | null>(null);
  const groupRef = useRef<THREE.Group>(null);
  const [portalTarget, setPortalTarget] = useState<THREE.Object3D | null>(null);
  const [ringVersion, setRingVersion] = useState(0);

  useEffect(() => {
    if (!modelReady) return;

    const root = modelGroupRef.current;
    const extrude = extrudeGroupRef.current;
    if (!root || !extrude) return;

    const mesh = findCuttingMesh(extrude);
    if (!mesh) return;

    profileRef.current = buildContourProfile(mesh);
    setPortalTarget(root);
    setRingVersion((v) => v + 1);
  }, [modelReady, modelGroupRef, extrudeGroupRef]);

  const edgeCurve = useMemo(() => {
    const profile = profileRef.current;
    if (!profile || profile.xzRing.length < 3) return null;

    return buildSharpClosedCurve(profile.xzRing);
  }, [ringVersion]);

  const tubularSegments = useMemo(() => {
    const count = profileRef.current?.xzRing.length ?? 0;
    return Math.max(64, count * 10);
  }, [ringVersion]);

  useFrame(() => {
    const profile = profileRef.current;
    const extrude = extrudeGroupRef.current;
    const group = groupRef.current;
    if (!profile || !extrude || !group) return;

    const edgeY =
      state.extrudeT <= 0
        ? profile.minY
        : cuttingEdgeY(profile, state.extrudeT);
    const lift = state.extrudeT > 0 ? profile.height * 0.035 : 0;
    group.position.y = extrude.position.y + edgeY + lift;
  });

  const visible =
    modelReady &&
    portalTarget != null &&
    profileRef.current != null &&
    edgeCurve != null &&
    state.extrudeT <= 0.02 &&
    state.showDetectedContour &&
    state.contourLineOpacity > 0.01;

  if (!visible) return null;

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
          color={HERO_MOMENT_CUTTERLAB_LIME}
          toneMapped={false}
          transparent
          opacity={state.contourLineOpacity}
          depthTest={false}
          depthWrite={false}
        />
      </mesh>
    </group>,
    portalTarget,
  );
}
