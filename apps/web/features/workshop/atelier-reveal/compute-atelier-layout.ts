import * as THREE from "three";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import { resolveMetricGridHalfExtentMm } from "@/features/workshop/atelier-reveal/build-metric-grid-lines";
import {
  buildMaxDimensionCote,
  resolveMaxDimensionMm,
  type MaxDimensionCoteLayout,
} from "@/features/workshop/atelier-reveal/build-max-dimension-cote";
import { resolveAtelierDimensions } from "@/features/workshop/atelier-reveal/resolve-atelier-dimensions";

const CUTTING_MESH_NAMES = [
  "ProductModelCuttingEdge",
  "ProductModelMesh",
  "ProductModelProduct",
  "ProductModelProductionProduct",
  "ProductModelHeroProduct",
] as const;

export interface AtelierLayout {
  footprint: THREE.Box3;
  widthMm: number;
  depthMm: number;
  footprintCenter: THREE.Vector3;
  gridHalfWidth: number;
  gridHalfDepth: number;
  unitsPerMm: number;
  maxDimensionCote: MaxDimensionCoteLayout | null;
}

function roundMm(value: number): number {
  return Math.round(value);
}

export function findCuttingEdgeMesh(root: THREE.Object3D): THREE.Mesh | null {
  for (const name of CUTTING_MESH_NAMES) {
    const obj = root.getObjectByName(name);
    if (obj instanceof THREE.Mesh) return obj;
  }
  return null;
}

function mmFromAxis(
  axisSize: number,
  unitsPerMm: number | null,
  fallbackMm: number,
): number {
  if (unitsPerMm && unitsPerMm > 0) {
    return roundMm(axisSize / unitsPerMm);
  }
  return fallbackMm;
}

export function computeAtelierLayout(
  modelRoot: THREE.Object3D,
  preview?: PreviewAssetView,
): AtelierLayout | null {
  const mesh = findCuttingEdgeMesh(modelRoot);
  if (!mesh) return null;

  modelRoot.updateWorldMatrix(true, true);
  mesh.updateWorldMatrix(true, false);

  const footprintWorld = new THREE.Box3().setFromObject(mesh);
  if (footprintWorld.isEmpty()) return null;

  const footprint = footprintWorld.clone();
  footprint.applyMatrix4(modelRoot.matrixWorld.clone().invert());

  const size = new THREE.Vector3();
  footprint.getSize(size);

  const manifestDims = resolveAtelierDimensions(preview);
  const unitsPerMm =
    typeof mesh.geometry.userData.viewerUnitsPerMm === "number"
      ? mesh.geometry.userData.viewerUnitsPerMm
      : null;

  const widthMm = mmFromAxis(
    size.x,
    unitsPerMm,
    manifestDims?.widthMm ?? roundMm(size.x * 80),
  );
  const depthMm = mmFromAxis(
    size.z,
    unitsPerMm,
    manifestDims?.depthMm ?? roundMm(size.z * 80),
  );

  const primaryMm = Math.max(widthMm, depthMm);

  const maxDimensionMm =
    preview?.workshopSize?.maxDimensionMm ?? primaryMm;
  const { halfWidthMm, halfDepthMm } = resolveMetricGridHalfExtentMm(
    widthMm,
    depthMm,
    maxDimensionMm,
  );

  const footprintCenter = new THREE.Vector3();
  footprint.getCenter(footprintCenter);

  const resolvedUnitsPerMm =
    unitsPerMm && unitsPerMm > 0
      ? unitsPerMm
      : primaryMm > 0
        ? Math.max(size.x, size.z) / primaryMm
        : 0.001;

  const maxDimensionCote = buildMaxDimensionCote(
    modelRoot,
    footprint,
    resolvedUnitsPerMm,
    resolveMaxDimensionMm(preview, maxDimensionMm),
  );

  return {
    footprint,
    widthMm,
    depthMm,
    footprintCenter,
    gridHalfWidth: halfWidthMm * resolvedUnitsPerMm,
    gridHalfDepth: halfDepthMm * resolvedUnitsPerMm,
    unitsPerMm: resolvedUnitsPerMm,
    maxDimensionCote,
  };
}
