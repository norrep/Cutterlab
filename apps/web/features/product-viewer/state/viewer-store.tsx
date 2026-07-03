"use client";

import { createContext, useContext, useMemo, useRef, type ReactNode } from "react";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import type { CameraHomeFrame } from "@/features/product-viewer/camera/frame-camera";

export interface ViewerStore {
  controlsRef: React.RefObject<OrbitControlsImpl | null>;
  modelGroupRef: React.RefObject<THREE.Group | null>;
  /** Groupe extrude — scale.y Hero Moment (lame seulement). */
  extrudeGroupRef: React.RefObject<THREE.Group | null>;
  /** Poignée + renforts — visibles en suspension uniquement. */
  accessoriesGroupRef: React.RefObject<THREE.Group | null>;
  /** Mesh produit complet — mode interactif post-animation. */
  productGroupRef: React.RefObject<THREE.Group | null>;
  homeFrameRef: React.MutableRefObject<CameraHomeFrame | null>;
  modelRotationRad: React.MutableRefObject<number>;
  modelRotationTargetRad: React.MutableRefObject<number>;
  framedRef: React.MutableRefObject<boolean>;
  motionCancelRef: React.MutableRefObject<(() => void) | null>;
}

const ViewerStoreContext = createContext<ViewerStore | null>(null);

export function ViewerStoreProvider({ children }: { children: ReactNode }) {
  const controlsRef = useRef<OrbitControlsImpl | null>(null);
  const modelGroupRef = useRef<THREE.Group | null>(null);
  const extrudeGroupRef = useRef<THREE.Group | null>(null);
  const accessoriesGroupRef = useRef<THREE.Group | null>(null);
  const productGroupRef = useRef<THREE.Group | null>(null);
  const homeFrameRef = useRef<CameraHomeFrame | null>(null);
  const modelRotationRad = useRef(0);
  const modelRotationTargetRad = useRef(0);
  const framedRef = useRef(false);
  const motionCancelRef = useRef<(() => void) | null>(null);

  const store = useMemo<ViewerStore>(
    () => ({
      controlsRef,
      modelGroupRef,
      extrudeGroupRef,
      accessoriesGroupRef,
      productGroupRef,
      homeFrameRef,
      modelRotationRad,
      modelRotationTargetRad,
      framedRef,
      motionCancelRef,
    }),
    [],
  );

  return (
    <ViewerStoreContext.Provider value={store}>{children}</ViewerStoreContext.Provider>
  );
}

export function useViewerStore(): ViewerStore {
  const store = useContext(ViewerStoreContext);
  if (!store) throw new Error("useViewerStore must be used within ViewerStoreProvider");
  return store;
}
