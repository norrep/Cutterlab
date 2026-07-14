"use client";

import { useEffect, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import { updateHeroProductMaterialUniforms } from "@/features/product-viewer/materials/create-hero-product-material";
import {
  isProductionMeshStaticPipeline,
  resolveDevSingleProductRenderMode,
  usePreviewAsset,
} from "@/features/product-viewer/state/preview-asset-context";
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
import { updateStaticProductionMaterialUniforms } from "@/features/product-viewer/materials/create-static-production-material";
import { computePresentationHeroRotation } from "@/features/workshop/hero-moment/compute-presentation-hero-rotation";
import { logPreviewV2Reveal } from "@/features/workshop/hero-moment/log-preview-v2-reveal";
import { publishPreviewV2RevealInstrumentation } from "@/features/workshop/hero-moment/preview-v2-reveal-instrumentation-store";
import {
  PRODUCTION_STATIC_LEVITATION,
  resolvePresentationPhase,
} from "@/features/workshop/hero-moment/production-static-levitation-config";

const CUTTING_MESH_NAMES = [
  "ProductModelCuttingEdge",
  "ProductModelMesh",
  "ProductModelHeroProduct",
  "ProductModelProduct",
  "ProductModelProductionProduct",
];
const CUTTING_SCALE_NAME = "ProductModelCuttingScale";
const HANDLE_MIN_SCALE = 0.04;
const SINGLE_PRODUCT_MIN_SCALE = 0.06;
const SINGLE_PRODUCT_OPACITY_FADE_END = 0.12;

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
      child.name === "ProductModelHeroProduct" ||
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

function applySingleProductAppearMaterial(
  mesh: THREE.Mesh,
  appearT: number,
  functionalColorT: number,
  useDiscardReveal: boolean,
): void {
  if (!(mesh.material instanceof THREE.MeshStandardMaterial)) return;
  const material = mesh.material;

  if (useDiscardReveal) {
    material.opacity = 1;
    material.transparent = false;
    material.depthWrite = true;
    updateHeroProductMaterialUniforms(material, {
      revealT: appearT,
      functionalColorT,
    });
    return;
  }

  const opacity =
    appearT < SINGLE_PRODUCT_OPACITY_FADE_END
      ? appearT / SINGLE_PRODUCT_OPACITY_FADE_END
      : 1;
  material.opacity = opacity;
  material.transparent = opacity < 0.999;
  material.depthWrite = opacity >= 0.999;
  updateHeroProductMaterialUniforms(material, {
    revealT: 1,
    functionalColorT,
  });
}

/** Hero Moment — multi-régions legacy ou apparition mesh unique (scale + fade). */
export function HeroMomentRig() {
  const preview = usePreviewAsset();
  const devRenderMode = resolveDevSingleProductRenderMode(preview);
  const { modelGroupRef, extrudeGroupRef, accessoriesGroupRef } = useViewerStore();
  const { state, workshopModelRotateY180, animationMode, armed, devRevealControl } =
    useHeroMoment();
  const minYRef = useRef(0.003);
  const handleMinYRef = useRef(0);
  const ribProfilesRef = useRef<RibGrowProfile[]>([]);
  const snappedRef = useRef(false);
  const singleProduct = animationMode === "single_product";
  const productionStatic =
    animationMode === "production_static" &&
    isProductionMeshStaticPipeline(preview);
  const singleMeshReveal = singleProduct || productionStatic;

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

    if (singleProduct || !accessories) return;

    const handle = accessories.getObjectByName("ProductModelHandle") as THREE.Mesh | undefined;
    if (handle) {
      handleMinYRef.current = readMinY(handle);
      handle.scale.set(1, 1, 1);
      handle.position.y = 0;
    }

    const ribs = collectRibMeshes(accessories);
    ribProfilesRef.current = ribs.map((rib) => buildRibGrowProfile(rib));
    for (const rib of ribs) {
      rib.scale.set(1, 1, 1);
      rib.position.set(0, 0, 0);
    }
  }, [
    accessoriesGroupRef,
    extrudeGroupRef,
    singleProduct,
    state.interactionEnabled,
    state.phase,
  ]);

  useEffect(() => {
    if (!state.interactionEnabled) return;
    if (snappedRef.current) return;
    snapHeroMomentRestPose(
      modelGroupRef.current,
      extrudeGroupRef.current,
      accessoriesGroupRef.current,
      singleMeshReveal,
    );
    snappedRef.current = true;
  }, [
    singleMeshReveal,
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
          singleMeshReveal,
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

    if (productionStatic) {
      const meshVisible = state.revealT >= 1;
      const presentation = computePresentationHeroRotation({
        presentationWeight: state.presentationT,
        workshopRotateY180: workshopModelRotateY180,
      });

      root.position.y = state.liftY;
      root.position.z = 0;
      root.rotation.set(
        state.flightRotationX,
        state.flightRotationY,
        state.flightRotationZ,
      );

      extrude.scale.set(1, 1, 1);
      extrude.position.y = 0;

      if (mesh?.material instanceof THREE.MeshStandardMaterial) {
        mesh.visible = meshVisible;
        mesh.material.opacity = meshVisible ? 1 : 0;
        mesh.material.transparent = false;
        mesh.material.depthWrite = true;
        updateStaticProductionMaterialUniforms(mesh.material, {
          functionalBandMix: state.functionalColorT,
        });
      }

      const phaseLabel = resolvePresentationPhase(state.elapsedMs);
      const revealMode =
        preview?.workshopPreview?.devProductionStaticValidationMode ?? "unknown";
      const revealTestState =
        devRevealControl?.manualElapsedMs != null && devRevealControl.paused
          ? devRevealControl.freezeMarker ?? "reveal_scrub"
          : "reveal_live";

      publishPreviewV2RevealInstrumentation({
        enabled: true,
        elapsedMs: state.elapsedMs,
        phase: phaseLabel,
        revealT: state.revealT,
        scaleY: 1,
        opacity: meshVisible ? 1 : 0,
        liftY: state.liftY,
        liftZ: state.liftZ,
        pitchDeg: (state.flightRotationX * 180) / Math.PI,
        yawDeg: (state.flightRotationY * 180) / Math.PI,
        rollDeg: (state.flightRotationZ * 180) / Math.PI,
        finalPitchDeg: (presentation.finalRotationX * 180) / Math.PI,
        finalYawDeg: (presentation.finalRotationY * 180) / Math.PI,
        finalRollDeg: (presentation.finalRotationZ * 180) / Math.PI,
        presentationPitchDeg: presentation.presentationPitchDeg,
        presentationYawDeg: presentation.presentationYawDeg,
        presentationRollDeg: presentation.presentationRollDeg,
        presentationT: state.presentationT,
        bandT: state.functionalColorT,
        orbitEnabled: state.interactionEnabled,
        armed,
        validationMode: revealMode,
        revealTestState,
        playbackSpeed: devRevealControl?.playbackSpeed ?? 1,
      });
      logPreviewV2Reveal({
        enabled: true,
        elapsedMs: state.elapsedMs,
        phase: phaseLabel,
        revealT: state.revealT,
        scaleY: 1,
        opacity: meshVisible ? 1 : 0,
        liftY: state.liftY,
        liftZ: state.liftZ,
        pitchDeg: (state.flightRotationX * 180) / Math.PI,
        yawDeg: (state.flightRotationY * 180) / Math.PI,
        rollDeg: (state.flightRotationZ * 180) / Math.PI,
        finalPitchDeg: (presentation.finalRotationX * 180) / Math.PI,
        finalYawDeg: (presentation.finalRotationY * 180) / Math.PI,
        finalRollDeg: (presentation.finalRotationZ * 180) / Math.PI,
        presentationPitchDeg: presentation.presentationPitchDeg,
        presentationYawDeg: presentation.presentationYawDeg,
        presentationRollDeg: presentation.presentationRollDeg,
        presentationT: state.presentationT,
        bandT: state.functionalColorT,
        orbitEnabled: state.interactionEnabled,
        armed,
        validationMode: revealMode,
        revealTestState,
        playbackSpeed: devRevealControl?.playbackSpeed ?? 1,
      });
      return;
    }

    if (singleProduct) {
      const freezeDevPose =
        devRenderMode === "standard_material" || devRenderMode === "hero_static";
      const useLegacyDiscardReveal = devRenderMode === "hero_current";

      if (freezeDevPose) {
        root.position.y = 0;
        root.rotation.set(0, 0, 0);
        extrude.position.y = 0;
        extrude.scale.set(1, 1, 1);
        if (mesh) {
          mesh.visible = true;
          if (devRenderMode === "hero_static") {
            applySingleProductAppearMaterial(mesh, 1, 1, false);
          } else if (mesh.material instanceof THREE.MeshStandardMaterial) {
            mesh.material.opacity = 1;
            mesh.material.transparent = false;
            mesh.material.depthWrite = true;
          }
        }
        setCuttingBladesVisible(extrude, true);
        return;
      }

      const appearT = state.revealT;
      const flightSign = workshopModelRotateY180 ? -1 : 1;
      root.position.y = state.liftY;
      root.rotation.set(
        state.flightRotationX * flightSign,
        state.flightRotationY * flightSign,
        state.flightRotationZ,
      );

      if (useLegacyDiscardReveal) {
        extrude.position.y = 0;
        extrude.scale.set(1, 1, 1);
        if (mesh) {
          applySingleProductAppearMaterial(
            mesh,
            appearT,
            state.functionalColorT,
            true,
          );
        }
        setCuttingBladesVisible(extrude, appearT > 0.02);
        return;
      }

      const scaleY = THREE.MathUtils.lerp(SINGLE_PRODUCT_MIN_SCALE, 1, appearT);
      extrude.scale.set(1, scaleY, 1);
      extrude.position.y = minYRef.current * (1 - scaleY);
      if (mesh) {
        applySingleProductAppearMaterial(
          mesh,
          appearT,
          state.functionalColorT,
          false,
        );
      }
      setCuttingBladesVisible(extrude, appearT > 0.001);
      return;
    }

    const flightSign = workshopModelRotateY180 ? -1 : 1;
    root.position.y = state.liftY;
    root.rotation.set(
      state.flightRotationX * flightSign,
      state.flightRotationY * flightSign,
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
