"use client";

import { useEffect, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
import { ribStaggerProgress } from "@/features/workshop/hero-moment/compute-hero-moment-state";
import { extrudeGroupOffsetY } from "@/features/workshop/hero-moment/hero-moment-contour-math";
import {
  applyRibGrow,
  buildRibGrowProfile,
  type RibGrowProfile,
} from "@/features/workshop/hero-moment/hero-moment-rib-grow";
import {
  collectRibMeshes,
  snapHeroMomentRestPose,
} from "@/features/workshop/hero-moment/hero-moment-rest-snap";
import { useHeroMoment } from "@/features/workshop/hero-moment/HeroMomentContext";

const CUTTING_MESH_NAMES = ["ProductModelCuttingEdge", "ProductModelMesh"];
const CUTTING_SCALE_NAME = "ProductModelCuttingScale";
const HANDLE_MIN_SCALE = 0.04;

function findCuttingMesh(group: THREE.Object3D): THREE.Mesh | undefined {
  for (const name of CUTTING_MESH_NAMES) {
    const mesh = group.getObjectByName(name) as THREE.Mesh | undefined;
    if (mesh) return mesh;
  }
  return undefined;
}

function findCuttingScaleGroup(extrude: THREE.Object3D): THREE.Object3D {
  return extrude.getObjectByName(CUTTING_SCALE_NAME) ?? extrude;
}

function setCuttingBladesVisible(group: THREE.Object3D, visible: boolean): void {
  group.traverse((child) => {
    if (!(child instanceof THREE.Mesh)) return;
    if (
      child.name === "ProductModelCuttingEdge" ||
      child.name === "ProductModelMesh" ||
      child.name === "ProductModelProduct" ||
      child.name.endsWith("CuttingZone")
    ) {
      child.visible = visible;
    }
  });
}

function readMinY(mesh: THREE.Mesh): number {
  mesh.geometry.computeBoundingBox();
  return mesh.geometry.boundingBox?.min.y ?? 0;
}

function applyHandleThicken(mesh: THREE.Mesh, progress: number, minY: number): void {
  if (progress >= 1) {
    mesh.scale.set(1, 1, 1);
    mesh.position.y = 0;
    mesh.visible = true;
    return;
  }

  const scaleY = Math.max(HANDLE_MIN_SCALE, progress);
  mesh.scale.set(1, scaleY, 1);
  mesh.position.y = minY * (1 - scaleY);
  mesh.visible = progress > HANDLE_MIN_SCALE;
}

/** Extrusion lame + poignée/renforts progressifs en suspension. */
export function HeroMomentRig() {
  const { modelGroupRef, extrudeGroupRef, accessoriesGroupRef } = useViewerStore();
  const { state } = useHeroMoment();
  const minYRef = useRef(0.003);
  const handleMinYRef = useRef(0);
  const ribProfilesRef = useRef<RibGrowProfile[]>([]);
  const snappedRef = useRef(false);

  useEffect(() => {
    if (state.interactionEnabled) return;

    const extrude = extrudeGroupRef.current;
    const accessories = accessoriesGroupRef.current;
    if (!extrude) return;

    snappedRef.current = false;

    const cutting = findCuttingMesh(extrude);
    if (cutting) {
      minYRef.current = readMinY(cutting);
    }

    const handle = accessories?.getObjectByName("ProductModelHandle") as THREE.Mesh | undefined;
    if (handle) {
      handleMinYRef.current = readMinY(handle);
      handle.scale.set(1, 1, 1);
      handle.position.y = 0;
    }

    if (accessories) {
      const ribs = collectRibMeshes(accessories);
      ribProfilesRef.current = ribs.map((rib) => buildRibGrowProfile(rib));
      for (const rib of ribs) {
        rib.scale.set(1, 1, 1);
        rib.position.set(0, 0, 0);
      }
    }
  }, [accessoriesGroupRef, extrudeGroupRef, state.interactionEnabled, state.phase]);

  useEffect(() => {
    if (!state.interactionEnabled) return;
    if (snappedRef.current) return;
    snapHeroMomentRestPose(
      modelGroupRef.current,
      extrudeGroupRef.current,
      accessoriesGroupRef.current,
    );
    snappedRef.current = true;
  }, [
    state.interactionEnabled,
    modelGroupRef,
    extrudeGroupRef,
    accessoriesGroupRef,
  ]);

  useFrame(() => {
    if (state.interactionEnabled) {
      if (!snappedRef.current) {
        snapHeroMomentRestPose(
          modelGroupRef.current,
          extrudeGroupRef.current,
          accessoriesGroupRef.current,
        );
        snappedRef.current = true;
      }
      return;
    }

    const root = modelGroupRef.current;
    const extrude = extrudeGroupRef.current;
    const accessories = accessoriesGroupRef.current;
    if (!root || !extrude) return;

    const mesh = findCuttingMesh(extrude);
    root.position.y = state.liftY;
    root.rotation.set(
      state.flightRotationX,
      state.flightRotationY,
      state.flightRotationZ,
    );

    if (accessories) {
      accessories.visible = state.accessoriesActive;

      const handle = accessories.getObjectByName("ProductModelHandle") as THREE.Mesh | undefined;
      if (handle) {
        applyHandleThicken(handle, state.handleThickenT, handleMinYRef.current);
      }

      const ribs = collectRibMeshes(accessories);
      ribs.forEach((rib, index) => {
        const profile = ribProfilesRef.current[index];
        if (!profile) return;
        const staggered = ribStaggerProgress(state.ribTraceT, index, ribs.length);
        const ribT = staggered * Math.min(1, state.extrudeT);
        applyRibGrow(rib, profile, ribT);
      });
    }

    if (state.extrudeT <= 0) {
      extrude.position.y = 0;
      findCuttingScaleGroup(extrude).scale.set(1, 1, 1);
      setCuttingBladesVisible(extrude, false);
      return;
    }

    const scaleY = Math.min(1, state.extrudeT);
    findCuttingScaleGroup(extrude).scale.set(1, scaleY, 1);
    extrude.position.y = extrudeGroupOffsetY(minYRef.current, scaleY);
    setCuttingBladesVisible(extrude, scaleY > 0.02);
  });

  return null;
}
