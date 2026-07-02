"use client";

import { useMemo } from "react";
import * as THREE from "three";
import { mergeVertices } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { PREVIEW_MODEL_TARGET_SIZE } from "@/features/workshop/preview/preview-config";
import { PreviewProductMaterial } from "@/features/workshop/preview/PreviewProductMaterial";
import { prepareProductGeometry } from "@/features/workshop/preview/preview-utils";

/** Fallback minimal si le STL Python ne charge pas. */
export function PreviewFallbackModel() {
  const geometry = useMemo(() => {
    const shape = new THREE.Shape();
    shape.absarc(0, 0, 0.48, 0, Math.PI * 2, false);
    const hole = new THREE.Path();
    hole.absarc(0, 0, 0.34, 0, Math.PI * 2, true);
    shape.holes.push(hole);

    const geom = new THREE.ExtrudeGeometry(shape, {
      depth: 0.14,
      bevelEnabled: true,
      bevelThickness: 0.01,
      bevelSize: 0.01,
      bevelSegments: 1,
    });
    geom.rotateX(-Math.PI / 2);
    const merged = mergeVertices(geom);
    merged.computeVertexNormals();
    return prepareProductGeometry(merged, PREVIEW_MODEL_TARGET_SIZE * 0.9);
  }, []);

  return (
    <mesh geometry={geometry} castShadow>
      <PreviewProductMaterial />
    </mesh>
  );
}
