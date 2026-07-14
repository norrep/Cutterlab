"use client";

import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
import { ATELIER_REVEAL_CONFIG } from "@/features/workshop/atelier-reveal/atelier-reveal-config";
import { AtelierMetricGrid, AtelierMetricGridLabels } from "@/features/workshop/atelier-reveal/AtelierRevealLines";
import { MaxDimensionCote } from "@/features/workshop/atelier-reveal/MaxDimensionCote";
import { buildMetricGridLines } from "@/features/workshop/atelier-reveal/build-metric-grid-lines";
import { buildMetricGridLabels } from "@/features/workshop/atelier-reveal/build-metric-grid-labels";
import { computeAtelierRevealState } from "@/features/workshop/atelier-reveal/compute-atelier-reveal-state";
import {
  computeAtelierLayout,
  type AtelierLayout,
} from "@/features/workshop/atelier-reveal/compute-atelier-layout";
import { useHeroMoment } from "@/features/workshop/hero-moment/HeroMomentContext";
import { ContextualMeasureSceneEffects } from "@/features/workshop/atelier-reveal/ContextualMeasureSceneEffects";
import { useContextualMeasureAnimationGeneration, useContextualMeasureDisplayOpacity, useContextualMeasureLiveMaxDimensionMm, useContextualMeasureOpacity, useContextualMeasurePinned } from "@/features/workshop/contextual-measure";
import { formatMeasureLabelMm } from "@/features/workshop/workshop-types";
import { CONTEXTUAL_MEASURE_CONFIG } from "@/features/workshop/contextual-measure/contextual-measure-config";
import {
  isRefiningPreviewActivity,
  usePreviewActivity,
  usePreviewStale,
} from "@/features/workshop/preview-activity";

interface AtelierRevealSceneProps {
  preview?: PreviewAssetView;
  modelVersion: number;
  layoutGeneration?: number;
  /** Synchronise le plateau avec la révélation Hero active. */
  heroRevealEnabled?: boolean;
}

const _center = new THREE.Vector3();
const _rot = new THREE.Matrix4();

/** Plateau de fabrication — grille métrique 10 mm. */
export function AtelierRevealScene({
  preview,
  modelVersion,
  layoutGeneration = 0,
  heroRevealEnabled = true,
}: AtelierRevealSceneProps) {
  const { modelGroupRef } = useViewerStore();
  const { state: momentState, animationMode } = useHeroMoment();
  const previewActivity = usePreviewActivity();
  const previewStale = usePreviewStale();
  const feedbackOpacity = useContextualMeasureOpacity();
  const measurePinned = useContextualMeasurePinned();
  const coteOpacity = useContextualMeasureDisplayOpacity();
  const measureAnimationGeneration = useContextualMeasureAnimationGeneration();
  const liveMaxDimensionMm = useContextualMeasureLiveMaxDimensionMm();
  const refiningPreview = isRefiningPreviewActivity(previewActivity);
  const plateauGroupRef = useRef<THREE.Group>(null);
  const coteGroupRef = useRef<THREE.Group>(null);
  const layoutRef = useRef<AtelierLayout | null>(null);

  const revealState = useMemo(
    () =>
      computeAtelierRevealState(
        momentState.elapsedMs,
        heroRevealEnabled,
        momentState.interactionEnabled,
        { productionStaticLevitation: animationMode === "production_static" },
      ),
    [animationMode, heroRevealEnabled, momentState.elapsedMs, momentState.interactionEnabled],
  );

  const layout = useMemo(() => {
    if (modelVersion <= 0 || !modelGroupRef.current) return null;
    const next = computeAtelierLayout(modelGroupRef.current, preview);
    layoutRef.current = next;
    return next;
  }, [layoutGeneration, modelGroupRef, modelVersion, preview]);

  const metricGrid = useMemo(() => {
    if (!layout) return null;
    return buildMetricGridLines(
      layout.gridHalfWidth,
      layout.gridHalfDepth,
      layout.unitsPerMm,
      ATELIER_REVEAL_CONFIG.tableY,
    );
  }, [layout]);

  const gridLabels = useMemo(() => {
    if (!layout) return null;
    const center = layout.footprintCenter;
    const footprint = layout.footprint;
    return buildMetricGridLabels({
      halfWidthWorld: layout.gridHalfWidth,
      halfDepthWorld: layout.gridHalfDepth,
      unitsPerMm: layout.unitsPerMm,
      footprintMinX: footprint.min.x - center.x,
      footprintMaxX: footprint.max.x - center.x,
      footprintMinZ: footprint.min.z - center.z,
      footprintMaxZ: footprint.max.z - center.z,
    });
  }, [layout]);

  const staleMultiplier =
    refiningPreview || previewStale
      ? ATELIER_REVEAL_CONFIG.plateauStaleMultiplier
      : 1;

  const measureGridFactor =
    1 - (1 - CONTEXTUAL_MEASURE_CONFIG.gridOpacityFactor) * feedbackOpacity;
  const plateauLevel = revealState.gridLevel * staleMultiplier * measureGridFactor;

  useFrame(() => {
    const model = modelGroupRef.current;
    const plateau = plateauGroupRef.current;
    const cote = coteGroupRef.current;
    const currentLayout = layoutRef.current;
    if (!model || !currentLayout) return;

    if (cote) {
      model.updateMatrixWorld(true);
      cote.matrix.copy(model.matrixWorld);
    }

    if (!plateau) return;

    _center.copy(currentLayout.footprintCenter);
    _rot.extractRotation(model.matrixWorld);
    _center.applyMatrix4(_rot);
    plateau.position.set(
      model.position.x + _center.x,
      0,
      model.position.z + _center.z,
    );
  });

  if (!layout || !metricGrid) return null;

  const measureLabel =
    liveMaxDimensionMm != null
      ? formatMeasureLabelMm(liveMaxDimensionMm)
      : layout.maxDimensionCote?.label;

  return (
    <>
      <ContextualMeasureSceneEffects intensity={feedbackOpacity} />
      <group ref={plateauGroupRef} name="AtelierPlateau">
        {revealState.showTable && plateauLevel > 0.001 ? (
          <>
            <AtelierMetricGrid lines={metricGrid} level={plateauLevel} />
            {gridLabels ? (
              <AtelierMetricGridLabels
                layout={gridLabels}
                unitsPerMm={layout.unitsPerMm}
                level={plateauLevel}
                tableY={ATELIER_REVEAL_CONFIG.tableY}
              />
            ) : null}
          </>
        ) : null}
      </group>
      {layout.maxDimensionCote ? (
        <group
          ref={coteGroupRef}
          name="AtelierMaxDimensionCote"
          matrixAutoUpdate={false}
        >
          <MaxDimensionCote
            cote={layout.maxDimensionCote}
            measureLabel={measureLabel}
            opacity={coteOpacity}
            feedbackOpacity={feedbackOpacity}
            pinned={measurePinned}
            animationGeneration={measureAnimationGeneration}
          />
        </group>
      ) : null}
    </>
  );
}
