import * as THREE from "three";
import {
  computeAtelierLayout,
  findCuttingEdgeMesh,
} from "./compute-atelier-layout";
import { normalizeProductionMeshForWorkshop } from "@/features/product-viewer/model/normalize-geometry";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const root = new THREE.Group();
const extrude = new THREE.Group();
extrude.name = "ProductModelExtrude";
root.add(extrude);

const box = new THREE.BoxGeometry(0.8, 0.2, 0.6);
const normalized = normalizeProductionMeshForWorkshop(box);
const mesh = new THREE.Mesh(
  normalized.product,
  new THREE.MeshStandardMaterial(),
);
mesh.name = "ProductModelProductionProduct";
extrude.add(mesh);

const found = findCuttingEdgeMesh(root);
assert(found?.name === "ProductModelProductionProduct", "findCuttingEdgeMesh — production static");

const layout = computeAtelierLayout(root, {
  workshopSize: { maxDimensionMm: 80, computedWidthMm: 80, computedHeightMm: 80 },
} as Parameters<typeof computeAtelierLayout>[1]);
assert(layout != null, "computeAtelierLayout — production static mesh");
assert(layout!.unitsPerMm > 0, "viewerUnitsPerMm transmis à la grille");
assert(layout!.gridHalfWidth > 0, "grille half width > 0");
assert(layout!.gridHalfDepth > 0, "grille half depth > 0");

const triangleCount = () => {
  const pos = normalized.product.getAttribute("position");
  return pos ? Math.floor(pos.count / 3) : 0;
};
const before = triangleCount();
const again = normalizeProductionMeshForWorkshop(box);
const after = again.product.getAttribute("position");
const afterCount = after ? Math.floor(after.count / 3) : 0;
assert(before === afterCount, "normalisation conserve le face count");

console.log("compute-atelier-layout-production-mesh.test.ts — OK");
