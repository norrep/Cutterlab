"use client";

import { Suspense, useEffect, useMemo } from "react";
import { useLoader } from "@react-three/fiber";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { useProductMaterial } from "@/features/product-viewer/rigs/MaterialRig";
import { normalizeStlGeometry } from "@/features/product-viewer/model/normalize-geometry";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";

interface StlMeshProps {
  url: string;
  onReady: () => void;
}

function StlMesh({ url, onReady }: StlMeshProps) {
  const raw = useLoader(STLLoader, url);
  const material = useProductMaterial();
  const geometry = useMemo(() => normalizeStlGeometry(raw), [raw]);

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

/** Charge et affiche un STL — indépendant du moteur Python. */
export function ProductModel({ modelUrl, onReady }: ProductModelProps) {
  const { modelGroupRef } = useViewerStore();

  return (
    <group ref={modelGroupRef}>
      <Suspense fallback={<ModelFallback />}>
        <StlMesh url={modelUrl} onReady={onReady} />
      </Suspense>
    </group>
  );
}
