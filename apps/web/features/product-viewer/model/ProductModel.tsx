"use client";

import { Suspense, useEffect, useMemo } from "react";
import { useLoader } from "@react-three/fiber";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import * as THREE from "three";
import { useProductMaterial } from "@/features/product-viewer/rigs/MaterialRig";
import { createCuttingZoneMaterial } from "@/features/product-viewer/materials/create-cutting-zone-material";
import {
  splitCuttingZoneGeometries,
} from "@/features/product-viewer/model/cutting-zone-geometry";
import {
  extractFirstMeshGeometry,
  extractGlbRegionGeometries,
  hasHeroMomentGlbRegions,
  normalizeGlbGeometry,
  normalizeGlbRegionGeometries,
  normalizeStlGeometry,
  type HeroMomentGlbRegion,
  type NormalizedGlbRegions,
} from "@/features/product-viewer/model/normalize-geometry";
import { isGlbUrl } from "@/features/product-viewer/model/preview-asset-utils";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";

interface MeshProps {
  url: string;
  onReady: () => void;
}

function RegionMesh({
  region,
  geometry,
  material,
  name,
}: {
  region: HeroMomentGlbRegion;
  geometry: THREE.BufferGeometry;
  material: THREE.Material;
  name?: string;
}) {
  const defaultNames: Record<HeroMomentGlbRegion, string> = {
    cutting_edge: "ProductModelCuttingEdge",
    handle: "ProductModelHandle",
  };

  return (
    <mesh
      geometry={geometry}
      material={material}
      name={name ?? defaultNames[region]}
      castShadow
      receiveShadow={false}
    />
  );
}

/** Lame — corps PLA + bandeau supérieur vert (zone de coupe ~1 mm). */
function CuttingEdgeMesh({
  geometry,
  zoneGeometry,
  bodyMaterial,
  zoneMaterial,
  name = "ProductModelCuttingEdge",
}: {
  geometry: THREE.BufferGeometry;
  zoneGeometry?: THREE.BufferGeometry;
  bodyMaterial: THREE.Material;
  zoneMaterial: THREE.Material;
  name?: string;
}) {
  const split = useMemo(
    () => (zoneGeometry ? null : splitCuttingZoneGeometries(geometry)),
    [geometry, zoneGeometry],
  );

  const bodyGeom = zoneGeometry ? geometry : split!.geometry;
  const zoneGeom = zoneGeometry ?? split!.zone;

  return (
    <>
      <mesh
        geometry={bodyGeom}
        material={bodyMaterial}
        name={name}
        castShadow
        receiveShadow={false}
      />
      {zoneGeom ? (
        <mesh
          geometry={zoneGeom}
          material={zoneMaterial}
          name={`${name}CuttingZone`}
          renderOrder={2}
          castShadow
          receiveShadow={false}
        />
      ) : null}
    </>
  );
}

function StlMesh({ url, onReady }: MeshProps) {
  const raw = useLoader(STLLoader, url);
  const material = useProductMaterial();
  const zoneMaterial = useMemo(() => createCuttingZoneMaterial(), []);
  const { extrudeGroupRef } = useViewerStore();
  const geometry = useMemo(() => normalizeStlGeometry(raw), [raw]);

  useEffect(() => {
    onReady();
  }, [geometry, onReady]);

  return (
    <group ref={extrudeGroupRef} name="ProductModelExtrude">
      <CuttingEdgeMesh
        geometry={geometry}
        bodyMaterial={material}
        zoneMaterial={zoneMaterial}
        name="ProductModelMesh"
      />
    </group>
  );
}

function hasHeroSplitRegions(regions: NormalizedGlbRegions): boolean {
  return regions.handle != null || regions.ribs.length > 0;
}

function GlbMesh({ url, onReady }: MeshProps) {
  const gltf = useLoader(GLTFLoader, url);
  const material = useProductMaterial();
  const zoneMaterial = useMemo(() => createCuttingZoneMaterial(), []);
  const { extrudeGroupRef, accessoriesGroupRef, productGroupRef } = useViewerStore();

  const regionGeometries = useMemo(() => {
    const raw = extractGlbRegionGeometries(gltf.scene);
    const normalized = normalizeGlbRegionGeometries(raw);
    if (hasHeroMomentGlbRegions(normalized)) {
      return normalized;
    }
    const legacy = normalizeGlbGeometry(extractFirstMeshGeometry(gltf.scene));
    return {
      cutting_edge: legacy,
      ribs: [],
      product: legacy,
    };
  }, [gltf.scene]);

  useEffect(() => {
    onReady();
  }, [regionGeometries, onReady]);

  const handle = regionGeometries.handle;
  const ribs = regionGeometries.ribs;
  const useSplitRegions = hasHeroSplitRegions(regionGeometries);

  if (useSplitRegions) {
    return (
      <group ref={extrudeGroupRef} name="ProductModelExtrude">
        <group name="ProductModelCuttingScale">
          <CuttingEdgeMesh
            geometry={regionGeometries.cutting_edge}
            zoneGeometry={regionGeometries.cutting_zone}
            bodyMaterial={material}
            zoneMaterial={zoneMaterial}
          />
        </group>
        {handle || ribs.length > 0 ? (
          <group ref={accessoriesGroupRef} name="ProductModelAccessories">
            {handle ? (
              <RegionMesh region="handle" geometry={handle} material={material} />
            ) : null}
            {ribs.map((geometry, index) => (
              <RegionMesh
                key={`rib-${index}`}
                region="handle"
                geometry={geometry}
                material={material}
                name={`ProductModelRib_${index}`}
              />
            ))}
          </group>
        ) : null}
      </group>
    );
  }

  const product = regionGeometries.product ?? regionGeometries.cutting_edge;
  return (
    <group ref={productGroupRef} name="ProductModelProductGroup">
      <CuttingEdgeMesh
        geometry={product}
        bodyMaterial={material}
        zoneMaterial={zoneMaterial}
        name="ProductModelProduct"
      />
    </group>
  );
}

function ModelFallback() {
  return null;
}

interface ProductModelProps {
  modelUrl: string;
  onReady: () => void;
}

/** Charge et affiche un Preview Asset (GLB) ou STL legacy. */
export function ProductModel({ modelUrl, onReady }: ProductModelProps) {
  const { modelGroupRef } = useViewerStore();
  const useGlb = isGlbUrl(modelUrl);

  return (
    <group ref={modelGroupRef} name="ProductModelRoot">
      <Suspense fallback={<ModelFallback />}>
        {useGlb ? (
          <GlbMesh url={modelUrl} onReady={onReady} />
        ) : (
          <StlMesh url={modelUrl} onReady={onReady} />
        )}
      </Suspense>
    </group>
  );
}
