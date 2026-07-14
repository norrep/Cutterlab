"use client";

import { Suspense, useEffect, useMemo, useRef } from "react";
import { useLoader } from "@react-three/fiber";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import * as THREE from "three";
import { VIEWER_CUTTING_ZONE_COLOR } from "@/features/product-viewer/config/viewer-config";
import { createHeroProductMaterial } from "@/features/product-viewer/materials/create-hero-product-material";
import { createCuttingZoneMaterial } from "@/features/product-viewer/materials/create-cutting-zone-material";
import {
  splitCuttingZoneGeometries,
} from "@/features/product-viewer/model/cutting-zone-geometry";
import {
  extractFirstMeshGeometry,
  extractGlbRegionGeometries,
  hasHeroMomentGlbRegions,
  isSingleProductGlb,
  normalizeGlbGeometry,
  normalizeGlbRegionGeometries,
  normalizeProductionMeshForWorkshop,
  normalizeSingleProductMesh,
  normalizeStlGeometry,
  type HeroMomentGlbRegion,
  type NormalizedGlbRegions,
  type NormalizedSingleProductMesh,
} from "@/features/product-viewer/model/normalize-geometry";
import { isGlbUrl } from "@/features/product-viewer/model/preview-asset-utils";
import {
  createPreviewPerformanceReporter,
} from "@/features/product-viewer/perf/preview-performance";
import {
  isProductionMeshStaticPipeline,
  isSingleProductShaderPipeline,
  resolveDevSingleProductRenderMode,
  usePreviewAsset,
} from "@/features/product-viewer/state/preview-asset-context";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
import { useProductMaterial } from "@/features/product-viewer/rigs/MaterialRig";
import { createStaticProductionMaterial, createStandardRawProductionMaterial } from "@/features/product-viewer/materials/create-static-production-material";
import {
  resolveDevProductionStaticValidationMode,
  resolveFunctionalBandEnabledForMode,
} from "@/features/product-viewer/materials/resolve-production-static-validation-mode";
import {
  buildDiagnosticMaskFromInstrumentation,
  computeProductionStaticBandInstrumentation,
  synthesizeFunctionalBandDescriptor,
} from "@/features/product-viewer/model/compute-production-static-band-instrumentation";
import { publishProductionStaticBandInstrumentation } from "@/features/product-viewer/model/production-static-band-instrumentation-store";
import { logProductionMeshDebug } from "@/features/product-viewer/model/log-production-mesh-debug";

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

function StaticProductionMesh({
  geometry,
  material,
}: {
  geometry: THREE.BufferGeometry;
  material: THREE.Material;
}) {
  const { extrudeGroupRef } = useViewerStore();

  return (
    <group ref={extrudeGroupRef} name="HeroProductRoot">
      <mesh
        geometry={geometry}
        material={material}
        name="ProductModelProductionProduct"
        castShadow
        receiveShadow={false}
      />
    </group>
  );
}

function SingleProductMesh({
  meshData,
  plaColor,
  functionalColor,
  useStandardMaterial = false,
  enableDiscard = false,
}: {
  meshData: NormalizedSingleProductMesh;
  plaColor: string;
  functionalColor: string;
  useStandardMaterial?: boolean;
  enableDiscard?: boolean;
}) {
  const { extrudeGroupRef } = useViewerStore();
  const productMaterial = useProductMaterial();
  const heroMaterial = useMemo(
    () =>
      createHeroProductMaterial({
        plaColor,
        functionalColor,
        bandTopY: meshData.bandTopY,
        bandBottomY: meshData.bandBottomY,
        revealMinY: meshData.revealMinY,
        revealMaxY: meshData.revealMaxY,
        enableDiscard,
      }),
    [
      meshData.bandBottomY,
      meshData.bandTopY,
      meshData.revealMaxY,
      meshData.revealMinY,
      plaColor,
      functionalColor,
      enableDiscard,
    ],
  );
  const material = useStandardMaterial ? productMaterial : heroMaterial;

  return (
    <group ref={extrudeGroupRef} name="ProductModelExtrude">
      <mesh
        geometry={meshData.product}
        material={material}
        name="ProductModelHeroProduct"
        castShadow
        receiveShadow={false}
      />
    </group>
  );
}

function GlbMesh({ url, onReady }: MeshProps) {
  const preview = usePreviewAsset();
  const productionStatic = isProductionMeshStaticPipeline(preview);
  const useStandardRawMaterial =
    productionStatic &&
    preview?.workshopPreview?.devProductionMaterialMode === "standard_raw";
  const shaderPipeline = isSingleProductShaderPipeline(preview);
  const perfReporter = useMemo(
    () =>
      process.env.NODE_ENV === "development"
        ? createPreviewPerformanceReporter(url)
        : null,
    [url],
  );

  useEffect(() => {
    if (!perfReporter) return;
    perfReporter.markFetchStart();
    fetch(url, { method: "HEAD" })
      .then((response) => {
        const length = Number(response.headers.get("content-length") ?? 0);
        perfReporter.markFetchEnd(length > 0 ? length : 0);
      })
      .catch(() => perfReporter.markFetchEnd(0));
  }, [perfReporter, url]);

  const gltf = useLoader(GLTFLoader, url);
  const atelierMaterial = useProductMaterial();
  const standardRawMaterial = useMemo(
    () => createStandardRawProductionMaterial(),
    [],
  );
  const zoneMaterial = useMemo(() => createCuttingZoneMaterial(), []);
  const { extrudeGroupRef, accessoriesGroupRef, productGroupRef } = useViewerStore();
  const plaColor = "#f5f5f0";
  const functionalColor = preview?.functionalBand?.color ?? VIEWER_CUTTING_ZONE_COLOR;

  const validationMode = resolveDevProductionStaticValidationMode(
    preview?.workshopPreview?.devProductionStaticValidationMode,
  );
  const bandEnabledForMode = resolveFunctionalBandEnabledForMode(validationMode);
  const diagnosticEnabled =
    process.env.NODE_ENV === "development" &&
    preview?.workshopPreview?.devFunctionalBandDiagnostic === true;

  const productionStaticMesh = useMemo(() => {
    if (!productionStatic) return null;
    perfReporter?.markParseEnd();
    const raw = extractGlbRegionGeometries(gltf.scene);
    if (!raw.product) return null;
    raw.product.computeBoundingBox();
    const sourceMinPreviewZ = raw.product.boundingBox?.min.z ?? 0;
    const rawPositions = raw.product.getAttribute("position");
    const rawFaceEstimate = rawPositions
      ? Math.floor(rawPositions.count / 3)
      : undefined;
    const normalized = normalizeProductionMeshForWorkshop(raw.product);
    return { ...normalized, rawFaceEstimate, sourceMinPreviewZ };
  }, [gltf.scene, perfReporter, productionStatic]);

  const effectiveFunctionalBandDescriptor = useMemo(() => {
    if (!bandEnabledForMode) return undefined;
    if (preview?.functionalBand?.enabled) return preview.functionalBand;
    return synthesizeFunctionalBandDescriptor(preview?.bounds);
  }, [bandEnabledForMode, preview?.bounds, preview?.functionalBand]);

  const staticFunctionalBand = useMemo(() => {
    const descriptor = effectiveFunctionalBandDescriptor;
    const geometry = productionStaticMesh?.product;
    if (
      !descriptor?.enabled ||
      descriptor.bandBottomPreviewZ == null ||
      descriptor.bandTopPreviewZ == null ||
      !productionStaticMesh ||
      !geometry
    ) {
      return undefined;
    }
    geometry.computeBoundingBox();
    const viewerMinY = geometry.boundingBox?.min.y ?? 0;
    return {
      functionalBandStart:
        viewerMinY +
        (descriptor.bandBottomPreviewZ - productionStaticMesh.sourceMinPreviewZ) *
          productionStaticMesh.unitsPerMm,
      functionalBandEnd:
        viewerMinY +
        (descriptor.bandTopPreviewZ - productionStaticMesh.sourceMinPreviewZ) *
          productionStaticMesh.unitsPerMm,
    };
  }, [effectiveFunctionalBandDescriptor, productionStaticMesh]);

  const bandInstrumentation = useMemo(() => {
    if (!staticFunctionalBand || !productionStaticMesh) return null;
    return computeProductionStaticBandInstrumentation(
      productionStaticMesh.product,
      staticFunctionalBand,
      productionStaticMesh.unitsPerMm,
    );
  }, [productionStaticMesh, staticFunctionalBand]);

  const diagnosticRegionMask = useMemo(() => {
    if (!diagnosticEnabled || !bandInstrumentation) return undefined;
    return buildDiagnosticMaskFromInstrumentation(bandInstrumentation);
  }, [bandInstrumentation, diagnosticEnabled]);

  const staticProductionMaterial = useMemo(
    () =>
      createStaticProductionMaterial({
        functionalColor,
        ...(bandEnabledForMode ? staticFunctionalBand : undefined),
        diagnosticRegionMask,
      }),
    [
      bandEnabledForMode,
      diagnosticRegionMask,
      functionalColor,
      staticFunctionalBand,
    ],
  );
  const material = productionStatic
    ? useStandardRawMaterial
      ? standardRawMaterial
      : staticProductionMaterial
    : atelierMaterial;

  useEffect(() => {
    if (!productionStatic) {
      publishProductionStaticBandInstrumentation(null);
      return;
    }
    publishProductionStaticBandInstrumentation(bandInstrumentation);
  }, [bandInstrumentation, productionStatic]);

  useEffect(() => {
    if (!productionStaticMesh) return;
    logProductionMeshDebug(
      validationMode,
      productionStaticMesh,
      material,
      productionStaticMesh.rawFaceEstimate,
    );
  }, [material, productionStaticMesh, validationMode]);

  const singleProductMesh = useMemo(() => {
    if (productionStatic) return null;
    perfReporter?.markParseEnd();
    const raw = extractGlbRegionGeometries(gltf.scene);
    const devMode = resolveDevSingleProductRenderMode(preview);
    const wantsSingleProduct =
      shaderPipeline || devMode != null || isSingleProductGlb(raw);
    if (!wantsSingleProduct) return null;
    if (!raw.product) return null;
    return normalizeSingleProductMesh(raw.product, preview?.functionalBand);
  }, [gltf.scene, perfReporter, preview, productionStatic, shaderPipeline]);

  const singleProductRender = useMemo(() => {
    const devMode = resolveDevSingleProductRenderMode(preview);
    return {
      useStandardMaterial: devMode === "standard_material",
      enableDiscard: devMode === "hero_current",
    };
  }, [preview]);

  const regionGeometries = useMemo(() => {
    if (productionStaticMesh || singleProductMesh) return null;
    perfReporter?.markParseEnd();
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
  }, [gltf.scene, perfReporter, productionStaticMesh, singleProductMesh]);

  useEffect(() => {
    onReady();
  }, [onReady, productionStaticMesh, regionGeometries, singleProductMesh]);

  if (productionStaticMesh) {
    return (
      <StaticProductionMesh
        geometry={productionStaticMesh.product}
        material={material}
      />
    );
  }

  if (singleProductMesh) {
    return (
      <SingleProductMesh
        meshData={singleProductMesh}
        plaColor={plaColor}
        functionalColor={functionalColor}
        useStandardMaterial={singleProductRender.useStandardMaterial}
        enableDiscard={singleProductRender.enableDiscard}
      />
    );
  }

  if (!regionGeometries) return null;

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
  /** false = charge en arrière-plan sans accrocher modelGroupRef (swap Sprint 5.4). */
  attachToStore?: boolean;
}

/** Charge et affiche un Preview Asset (GLB) ou STL legacy. */
export function ProductModel({
  modelUrl,
  onReady,
  attachToStore = true,
}: ProductModelProps) {
  const { modelGroupRef } = useViewerStore();
  const detachedRef = useRef<THREE.Group>(null);
  const rootRef = attachToStore ? modelGroupRef : detachedRef;
  const useGlb = isGlbUrl(modelUrl);

  return (
    <group ref={rootRef} name="ProductModelRoot">
      <Suspense fallback={<ModelFallback />}>
        {useGlb ? (
          <GlbMesh key={modelUrl} url={modelUrl} onReady={onReady} />
        ) : (
          <StlMesh key={modelUrl} url={modelUrl} onReady={onReady} />
        )}
      </Suspense>
    </group>
  );
}
