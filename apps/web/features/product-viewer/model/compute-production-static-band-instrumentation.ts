import * as THREE from "three";
import type { FunctionalBandDescriptor } from "@/features/product-viewer/types/preview-asset";
import { VIEWER_MODEL } from "@/features/product-viewer/config/viewer-config";

export const PRODUCTION_STATIC_BAND_COORDINATE_SPACE =
  "viewer Y-up (normalized après rotateX(-π/2))";

export interface ProductionStaticBandViewerBounds {
  functionalBandStart: number;
  functionalBandEnd: number;
}

export interface ProductionStaticBandInstrumentation {
  coordinateSpace: string;
  functionalBandStart: number;
  functionalBandEnd: number;
  cuttingZoneHeightMm: number;
  bladeBodyMinY: number;
  bladeBodyMaxY: number;
  handleMinY: number;
  handleMaxY: number;
  ribMinY: number;
  ribMaxY: number;
  meshMinY: number;
  meshMaxY: number;
  unitsPerMm: number;
}

/** Seuils diagnostic shader — estimations monobloc (pas de clip géométrique). */
export interface ProductionStaticDiagnosticMask {
  bandStart: number;
  bandEnd: number;
  handleMaxY: number;
  ribMinY: number;
  ribMaxY: number;
}

export function synthesizeFunctionalBandDescriptor(
  bounds: { min: [number, number, number]; max: [number, number, number] } | undefined,
  heightMm = VIEWER_MODEL.cuttingZoneMm,
): FunctionalBandDescriptor | undefined {
  if (!bounds) return undefined;
  const bandTopPreviewZ = bounds.max[2];
  const bandBottomPreviewZ = bandTopPreviewZ - heightMm;
  return {
    enabled: true,
    heightMm,
    color: "#c5ef00",
    bandTopPreviewZ,
    bandBottomPreviewZ,
  };
}

export function computeProductionStaticBandInstrumentation(
  geometry: THREE.BufferGeometry,
  band: ProductionStaticBandViewerBounds,
  unitsPerMm: number,
): ProductionStaticBandInstrumentation {
  geometry.computeBoundingBox();
  const box = geometry.boundingBox;
  const meshMinY = box?.min.y ?? 0;
  const meshMaxY = box?.max.y ?? 0;
  const { functionalBandStart, functionalBandEnd } = band;
  const cuttingZoneHeightMm = Math.max(
    0,
    (functionalBandEnd - functionalBandStart) / Math.max(unitsPerMm, 1e-9),
  );

  const handleMaxY = functionalBandStart;
  const ribSpan = Math.max(0, functionalBandStart - meshMinY);
  const ribMinY = meshMinY + ribSpan * 0.55;
  const ribMaxY = functionalBandStart;

  return {
    coordinateSpace: PRODUCTION_STATIC_BAND_COORDINATE_SPACE,
    functionalBandStart,
    functionalBandEnd,
    cuttingZoneHeightMm,
    bladeBodyMinY: functionalBandEnd,
    bladeBodyMaxY: meshMaxY,
    handleMinY: meshMinY,
    handleMaxY,
    ribMinY,
    ribMaxY,
    meshMinY,
    meshMaxY,
    unitsPerMm,
  };
}

export function buildDiagnosticMaskFromInstrumentation(
  instrumentation: ProductionStaticBandInstrumentation,
): ProductionStaticDiagnosticMask {
  return {
    bandStart: instrumentation.functionalBandStart,
    bandEnd: instrumentation.functionalBandEnd,
    handleMaxY: instrumentation.handleMaxY,
    ribMinY: instrumentation.ribMinY,
    ribMaxY: instrumentation.ribMaxY,
  };
}
