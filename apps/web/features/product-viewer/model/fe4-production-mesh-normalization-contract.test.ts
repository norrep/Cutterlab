import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import * as THREE from "three";
import { normalizeProductionMeshForWorkshop } from "@/features/product-viewer/model/normalize-geometry";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const repoRoot = resolve(__dirname, "../../../../../");
const normalizeSource = readFileSync(
  resolve(repoRoot, "apps/web/features/product-viewer/model/normalize-geometry.ts"),
  "utf8",
);

assert(
  normalizeSource.includes("source.deleteAttribute(\"normal\")"),
  "FE4 viewer contract — GLB export normals stripped before workshop normalize",
);
assert(
  normalizeSource.includes("geometry.computeVertexNormals()"),
  "FE4 viewer contract — workshop path recomputes vertex normals (viewer-only)",
);

const box = new THREE.BoxGeometry(0.9, 0.25, 0.55);
box.computeVertexNormals();
const before = box.getAttribute("normal");
assert(before != null, "fixture geometry carries normals");

const normalized = normalizeProductionMeshForWorkshop(box);
const after = normalized.product.getAttribute("normal");
assert(after != null, "normalizeProductionMeshForWorkshop — normals present after recompute");
assert(after.count === normalized.product.getAttribute("position")!.count, "normal count matches position");

const materialSource = readFileSync(
  resolve(repoRoot, "apps/web/features/product-viewer/materials/create-static-production-material.ts"),
  "utf8",
);
assert(
  materialSource.includes("DoubleSide"),
  "FE4 documents temporary DoubleSide viewer workaround — not removed in this FE",
);

console.log("fe4-production-mesh-normalization-contract.test.ts — OK");
