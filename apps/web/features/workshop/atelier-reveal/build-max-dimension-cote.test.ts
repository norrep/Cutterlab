import * as THREE from "three";
import {
  buildMaxDimensionCote,
  computeOrientedBox2D,
  resolveMaxDimensionMm,
  resolveOrientedAxes2D,
} from "./build-max-dimension-cote";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function assertNear(actual: number, expected: number, message: string): void {
  if (Math.abs(actual - expected) > 0.08) {
    throw new Error(`${message}: expected ~${expected}, got ${actual}`);
  }
}

const horizontal = [
  new THREE.Vector2(-0.4, -0.1),
  new THREE.Vector2(0.4, -0.1),
  new THREE.Vector2(0.4, 0.1),
  new THREE.Vector2(-0.4, 0.1),
];
const hAxis = resolveOrientedAxes2D(horizontal);
assertNear(Math.abs(hAxis.axisUx), 1, "wide shape aligns on U");

const box = computeOrientedBox2D(horizontal, 0);
assert(box != null, "obb builds");
assert(box!.maxU - box!.minU > box!.maxV - box!.minV, "wide obb spans U");

const footprint = new THREE.Box3(
  new THREE.Vector3(-0.4, 0, -0.2),
  new THREE.Vector3(0.4, 0.02, 0.2),
);
const modelRoot = new THREE.Group();
const mesh = new THREE.Mesh(
  new THREE.BoxGeometry(0.8, 0.02, 0.4),
  new THREE.MeshBasicMaterial(),
);
mesh.name = "ProductModelCuttingEdge";
mesh.position.set(0, 0.01, 0);
modelRoot.add(mesh);
modelRoot.updateMatrixWorld(true);

const cote = buildMaxDimensionCote(modelRoot, footprint, 0.01, 140);
assert(cote != null, "attached measure builds");
assert(cote!.label === "140 mm", "label uses millimeters");
assert(cote!.pointA.y > footprint.max.y, "measure floats above the tool");
assert(cote!.labelPosition.y > cote!.pointA.y, "label sits above the measure line");
assert(cote!.pointA.distanceTo(cote!.pointB) > 0.5, "points span the drawing");

assert(resolveMaxDimensionMm(undefined, 140) === 140, "fallback max dimension");
assert(
  resolveMaxDimensionMm(
    { workshopSize: { maxDimensionMm: 120 } } as Parameters<typeof resolveMaxDimensionMm>[0],
    140,
  ) === 120,
  "manifest max dimension wins",
);

const spanX = Math.abs(cote!.pointB.x - cote!.pointA.x);
const spanZ = Math.abs(cote!.pointB.z - cote!.pointA.z);
assert(spanX > spanZ, "wide cutter measured along X");

console.log("build-max-dimension-cote.test.ts — all assertions passed");
