import assert from "node:assert/strict";
import * as THREE from "three";
import {
  screenPixelsToWorldUnits,
  worldUnitsPerScreenPixel,
} from "./compute-screen-space-scale";

const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 100);
camera.position.set(0, 2, 3);
camera.lookAt(0, 0, 0);
camera.updateMatrixWorld();

const near = new THREE.Vector3(0, 0, 0);
const far = new THREE.Vector3(0, 0, 10);

const nearPx = worldUnitsPerScreenPixel(camera, near, 800);
const farPx = worldUnitsPerScreenPixel(camera, far, 800);
assert(farPx > nearPx, "world units per pixel grow with distance");

const nearLine = screenPixelsToWorldUnits(2.5, camera, near, 800);
const farLine = screenPixelsToWorldUnits(2.5, camera, far, 800);
assert(farLine > nearLine, "same pixel width maps to larger world size when farther");

console.log("compute-screen-space-scale.test.ts — ok");
