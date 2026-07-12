import * as THREE from "three";
import type { NormalizedProductionWorkshopMesh } from "@/features/product-viewer/model/normalize-geometry";

export interface ProductionMeshDebugSnapshot {
  faceCount: number;
  triangleCount: number;
  bboxBefore?: [number, number, number];
  bboxAfter: [number, number, number];
  meshCount: number;
  unitsPerMm: number;
  cullingMode: string;
  normalsPresent: boolean;
  normalsRecalculated: boolean;
  transformSteps: string[];
}

function bboxSize(geometry: THREE.BufferGeometry): [number, number, number] {
  geometry.computeBoundingBox();
  const box = geometry.boundingBox;
  if (!box) return [0, 0, 0];
  const size = new THREE.Vector3();
  box.getSize(size);
  return [size.x, size.y, size.z];
}

export function logProductionMeshDebug(
  label: string,
  meshData: NormalizedProductionWorkshopMesh,
  material: THREE.Material,
  rawFaceCount?: number,
): void {
  if (process.env.NODE_ENV !== "development") return;

  const geometry = meshData.product;
  const position = geometry.getAttribute("position");
  const triangleCount = position ? Math.floor(position.count / 3) : 0;
  const normalAttr = geometry.getAttribute("normal");
  const side =
    material instanceof THREE.MeshStandardMaterial
      ? material.side === THREE.DoubleSide
        ? "DoubleSide"
        : material.side === THREE.BackSide
          ? "BackSide"
          : "FrontSide"
      : "unknown";

  const snapshot: ProductionMeshDebugSnapshot = {
    faceCount: triangleCount,
    triangleCount,
    bboxAfter: bboxSize(geometry),
    meshCount: 1,
    unitsPerMm: meshData.unitsPerMm,
    cullingMode: side,
    normalsPresent: normalAttr != null && normalAttr.count > 0,
    normalsRecalculated: true,
    transformSteps: meshData.transformSteps,
  };

  if (rawFaceCount != null) {
    snapshot.faceCount = rawFaceCount;
  }

  console.info(
    [
      "[production-mesh-debug]",
      label,
      `faces(triangles): ${snapshot.triangleCount}`,
      rawFaceCount != null ? `raw-positions/3: ${rawFaceCount}` : null,
      `bbox-after: ${snapshot.bboxAfter.map((v) => v.toFixed(4)).join(" × ")}`,
      `unitsPerMm: ${snapshot.unitsPerMm.toFixed(6)}`,
      `meshes: ${snapshot.meshCount}`,
      `culling: ${snapshot.cullingMode}`,
      `normals: ${snapshot.normalsPresent ? "present" : "missing"}`,
      `steps: ${snapshot.transformSteps.join(" → ")}`,
    ]
      .filter(Boolean)
      .join("\n"),
  );
}
