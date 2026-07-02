"use client";

import { useMemo } from "react";
import { useLoader } from "@react-three/fiber";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { PREVIEW_MATERIAL } from "@/features/workshop/preview/preview-config";

interface PreviewModelProps {
  url: string;
}

export function PreviewModel({ url }: PreviewModelProps) {
  const geometry = useLoader(STLLoader, url);

  const centeredGeometry = useMemo(() => {
    const next = geometry.clone();
    next.computeBoundingBox();
    next.center();
    next.computeVertexNormals();
    return next;
  }, [geometry]);

  return (
    <mesh
      geometry={centeredGeometry}
      castShadow
      receiveShadow
      rotation={[-Math.PI / 2, 0, 0]}
    >
      <meshStandardMaterial
        color={PREVIEW_MATERIAL.color}
        roughness={PREVIEW_MATERIAL.roughness}
        metalness={PREVIEW_MATERIAL.metalness}
      />
    </mesh>
  );
}
