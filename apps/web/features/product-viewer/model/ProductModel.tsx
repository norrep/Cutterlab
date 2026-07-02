"use client";

import { Suspense, useEffect, useMemo } from "react";
import { useLoader } from "@react-three/fiber";
import { useGLTF } from "@react-three/drei";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { useProductMaterial } from "@/features/product-viewer/rigs/MaterialRig";
import {
  extractFirstMeshGeometry,
  normalizeGlbGeometry,
  normalizeStlGeometry,
} from "@/features/product-viewer/model/normalize-geometry";
import { isGlbUrl } from "@/features/product-viewer/model/preview-asset-utils";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";

interface MeshProps {
  url: string;
  onReady: () => void;
}

function StlMesh({ url, onReady }: MeshProps) {
  const raw = useLoader(STLLoader, url);
  const material = useProductMaterial();
  const geometry = useMemo(() => normalizeStlGeometry(raw), [raw]);

  useEffect(() => {
    onReady();
  }, [geometry, onReady]);

  return <mesh geometry={geometry} material={material} />;
}

function GlbMesh({ url, onReady }: MeshProps) {
  const gltf = useGLTF(url);
  const material = useProductMaterial();
  const geometry = useMemo(() => {
    const raw = extractFirstMeshGeometry(gltf.scene);
    return normalizeGlbGeometry(raw);
  }, [gltf.scene]);

  useEffect(() => {
    onReady();
  }, [geometry, onReady]);

  return <mesh geometry={geometry} material={material} />;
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
    <group ref={modelGroupRef}>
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
