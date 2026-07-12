"use client";

import { useEffect, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";
import { createPreviewPerformanceReporter } from "@/features/product-viewer/perf/preview-performance";

function countSceneStats(root: THREE.Object3D): { triangles: number; drawCalls: number } {
  let triangles = 0;
  let drawCalls = 0;
  root.traverse((child) => {
    if (!(child instanceof THREE.Mesh)) return;
    if (!child.visible) return;
    const geom = child.geometry;
    if (!geom) return;
    drawCalls += 1;
    if (geom.index) {
      triangles += geom.index.count / 3;
    } else if (geom.attributes.position) {
      triangles += geom.attributes.position.count / 3;
    }
  });
  return { triangles: Math.round(triangles), drawCalls };
}

interface PreviewPerformanceSamplerProps {
  modelUrl: string;
  enabled: boolean;
  modelReady: boolean;
}

/** Dev only — FPS + draw calls après premier rendu. */
export function PreviewPerformanceSampler({
  modelUrl,
  enabled,
  modelReady,
}: PreviewPerformanceSamplerProps) {
  const { scene } = useThree();
  const reportedRef = useRef(false);
  const reporter = createPreviewPerformanceReporter(modelUrl);

  useEffect(() => {
    if (!enabled || !modelReady || reportedRef.current) return;
    reportedRef.current = true;
    const stats = countSceneStats(scene);
    reporter.markSceneReady();
    reporter.markFirstFrame(stats);
    reporter.startFpsSample(() => countSceneStats(scene));
  }, [enabled, modelReady, modelUrl, reporter, scene]);

  useFrame(() => {
    /* Le sampler s'appuie sur requestAnimationFrame côté reporter pour le FPS. */
  });

  return null;
}
