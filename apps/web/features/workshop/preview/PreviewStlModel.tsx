"use client";

import { useEffect, useMemo } from "react";
import { useLoader } from "@react-three/fiber";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { PreviewProductMaterial } from "@/features/workshop/preview/PreviewProductMaterial";
import {
  auditGeometry,
  prepareStlGeometry,
  previewDebugLog,
} from "@/features/workshop/preview/preview-utils";

interface PreviewStlModelProps {
  url: string;
  onLoaded?: () => void;
}

export function PreviewStlModel({ url, onLoaded }: PreviewStlModelProps) {
  const rawGeometry = useLoader(STLLoader, url);

  const geometry = useMemo(() => {
    const prepared = prepareStlGeometry(rawGeometry);
    auditGeometry(prepared, `stl:${url}`);
    previewDebugLog("STL loaded", url, {
      vertices: prepared.getAttribute("position")?.count ?? 0,
    });
    return prepared;
  }, [rawGeometry, url]);

  useEffect(() => {
    onLoaded?.();
  }, [onLoaded]);

  return (
    <mesh geometry={geometry} castShadow>
      <PreviewProductMaterial />
    </mesh>
  );
}
