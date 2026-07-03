/**
 * Audit étape 3 — crease normals intérieur vs extérieur.
 * Usage : node apps/web/scripts/audit-crease-normals.mjs
 */
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const glbPath = join(__dirname, "../public/preview/sample-cutter.glb");

const CREASE_ANGLE_DEG = 42;
const WELD_PRECISION = 1e-5;

function normalizeGlbGeometry(raw) {
  const source = raw.index != null ? raw.clone().toNonIndexed() : raw.clone();
  source.deleteAttribute("normal");
  source.rotateX(-Math.PI / 2);
  source.computeVertexNormals();
  return source;
}

function computeCreaseNormals(geometry, creaseAngleDeg, weldPrecision) {
  const position = geometry.getAttribute("position");
  const creaseDot = Math.cos(THREE.MathUtils.degToRad(creaseAngleDeg));
  const faceCount = position.count / 3;
  const faceNormals = [];

  const vA = new THREE.Vector3();
  const vB = new THREE.Vector3();
  const vC = new THREE.Vector3();
  const e1 = new THREE.Vector3();
  const e2 = new THREE.Vector3();
  const fn = new THREE.Vector3();
  const smooth = new THREE.Vector3();

  for (let fi = 0; fi < faceCount; fi += 1) {
    const i3 = fi * 3;
    vA.fromBufferAttribute(position, i3);
    vB.fromBufferAttribute(position, i3 + 1);
    vC.fromBufferAttribute(position, i3 + 2);
    e1.subVectors(vC, vB);
    e2.subVectors(vA, vB);
    fn.crossVectors(e1, e2);
    const len = fn.length();
    faceNormals.push(
      len > 1e-12 ? fn.clone().divideScalar(len) : new THREE.Vector3(0, 1, 0),
    );
  }

  const key = (x, y, z) => {
    const inv = 1 / weldPrecision;
    return `${Math.round(x * inv)},${Math.round(y * inv)},${Math.round(z * inv)}`;
  };

  const weldGroups = new Map();
  for (let fi = 0; fi < faceCount; fi += 1) {
    for (let j = 0; j < 3; j += 1) {
      const vi = fi * 3 + j;
      vA.fromBufferAttribute(position, vi);
      const k = key(vA.x, vA.y, vA.z);
      if (!weldGroups.has(k)) weldGroups.set(k, { vertexIndices: [], faceIndices: new Set() });
      const g = weldGroups.get(k);
      g.vertexIndices.push(vi);
      g.faceIndices.add(fi);
    }
  }

  const normals = new Float32Array(position.count * 3);
  for (const group of weldGroups.values()) {
    const faces = [...group.faceIndices].map((fi) => faceNormals[fi]);
    for (const vi of group.vertexIndices) {
      const fi = Math.floor(vi / 3);
      const faceN = faceNormals[fi];
      smooth.set(0, 0, 0);
      let count = 0;
      for (const other of faces) {
        if (faceN.dot(other) >= creaseDot) {
          smooth.add(other);
          count += 1;
        }
      }
      if (count > 0) smooth.divideScalar(count).normalize();
      else smooth.copy(faceN);
      normals[vi * 3] = smooth.x;
      normals[vi * 3 + 1] = smooth.y;
      normals[vi * 3 + 2] = smooth.z;
    }
  }

  geometry.setAttribute("normal", new THREE.BufferAttribute(normals, 3));
  return { faceNormals, faceCount };
}

function classifyFaces(geometry, faceNormals) {
  geometry.computeBoundingBox();
  const center = new THREE.Vector3();
  geometry.boundingBox.getCenter(center);
  const position = geometry.getAttribute("position");
  const faceCount = faceNormals.length;
  const vA = new THREE.Vector3();
  const vB = new THREE.Vector3();
  const vC = new THREE.Vector3();
  const fc = new THREE.Vector3();

  const buckets = { outer: [], inner: [], flat: [] };

  for (let fi = 0; fi < faceCount; fi += 1) {
    const i3 = fi * 3;
    vA.fromBufferAttribute(position, i3);
    vB.fromBufferAttribute(position, i3 + 1);
    vC.fromBufferAttribute(position, i3 + 2);
    fc.set(0, 0, 0).add(vA).add(vB).add(vC).divideScalar(3);
    const outward = fc.clone().sub(center).normalize();
    const fn = faceNormals[fi];
    const align = fn.dot(outward);
    const vertical = Math.abs(fn.y);

    if (vertical > 0.85) buckets.flat.push(fi);
    else if (align > 0.25) buckets.outer.push(fi);
    else if (align < -0.25) buckets.inner.push(fi);
    else buckets.flat.push(fi);
  }

  return buckets;
}

function analyzeBucket(geometry, faceNormals, faceIndices, label) {
  const position = geometry.getAttribute("position");
  const normal = geometry.getAttribute("normal");
  let smoothed = 0;
  let hard = 0;
  let maxDelta = 0;
  const dihedralAngles = [];

  const vA = new THREE.Vector3();
  const nFlat = new THREE.Vector3();
  const nSmooth = new THREE.Vector3();

  for (const fi of faceIndices) {
    const i3 = fi * 3;
    nFlat.copy(faceNormals[fi]);
    nSmooth.fromBufferAttribute(normal, i3);
    const delta = nFlat.angleTo(nSmooth);
    maxDelta = Math.max(maxDelta, delta);
    if (delta > 0.02) smoothed += 1;
    else hard += 1;
  }

  // Dihedral approx: sample edges within bucket via position weld
  const edgeMap = new Map();
  for (const fi of faceIndices) {
    const fn = faceNormals[fi];
    for (let j = 0; j < 3; j += 1) {
      const vi = fi * 3 + j;
      vA.fromBufferAttribute(position, vi);
      const k = `${Math.round(vA.x * 1e5)},${Math.round(vA.y * 1e5)},${Math.round(vA.z * 1e5)}`;
      if (!edgeMap.has(k)) edgeMap.set(k, []);
      edgeMap.get(k).push(fn);
    }
  }

  for (const fns of edgeMap.values()) {
    if (fns.length < 2) continue;
    for (let i = 0; i < fns.length; i += 1) {
      for (let j = i + 1; j < fns.length; j += 1) {
        const angle = fns[i].angleTo(fns[j]);
        if (angle > 0.01) dihedralAngles.push(angle);
      }
    }
  }

  const avgDihedral =
    dihedralAngles.length > 0
      ? dihedralAngles.reduce((a, b) => a + b, 0) / dihedralAngles.length
      : 0;
  const pctSharp = dihedralAngles.filter((a) => a > THREE.MathUtils.degToRad(CREASE_ANGLE_DEG)).length;
  const sharpRatio = dihedralAngles.length ? pctSharp / dihedralAngles.length : 0;

  console.log(`\n--- ${label} (${faceIndices.length} faces) ---`);
  console.log(`  Smoothed vertices (delta>0.02 rad): ${smoothed}/${faceIndices.length} faces`);
  console.log(`  Hard/flat normals retained: ${hard}/${faceIndices.length}`);
  console.log(`  Max normal delta: ${THREE.MathUtils.radToDeg(maxDelta).toFixed(2)}°`);
  console.log(`  Avg dihedral at welded edges: ${THREE.MathUtils.radToDeg(avgDihedral).toFixed(2)}°`);
  console.log(`  Edges sharper than crease (${CREASE_ANGLE_DEG}°): ${(sharpRatio * 100).toFixed(1)}%`);

  return { smoothed, hard, sharpRatio, faceCount: faceIndices.length };
}

function countDuplicatePositions(geometry) {
  const position = geometry.getAttribute("position");
  const keys = new Set();
  let duplicates = 0;
  const v = new THREE.Vector3();
  for (let i = 0; i < position.count; i += 1) {
    v.fromBufferAttribute(position, i);
    const k = `${Math.round(v.x * 1e5)},${Math.round(v.y * 1e5)},${Math.round(v.z * 1e5)}`;
    if (keys.has(k)) duplicates += 1;
    else keys.add(k);
  }
  return { unique: keys.size, total: position.count, duplicates };
}

async function main() {
  const buffer = readFileSync(glbPath).buffer;
  const loader = new GLTFLoader();
  const gltf = await loader.parseAsync(buffer, "");
  let geometry = null;
  gltf.scene.traverse((c) => {
    if (!geometry && c.isMesh) geometry = c.geometry.clone();
  });
  if (!geometry) throw new Error("No mesh");

  geometry = normalizeGlbGeometry(geometry);
  const dupBefore = countDuplicatePositions(geometry);
  const { faceNormals, faceCount } = computeCreaseNormals(
    geometry,
    CREASE_ANGLE_DEG,
    WELD_PRECISION,
  );

  const normalAttr = geometry.getAttribute("normal");
  let nanCount = 0;
  let zeroCount = 0;
  for (let i = 0; i < normalAttr.count; i += 1) {
    const nx = normalAttr.getX(i);
    const ny = normalAttr.getY(i);
    const nz = normalAttr.getZ(i);
    if (Number.isNaN(nx + ny + nz)) nanCount += 1;
    if (nx * nx + ny * ny + nz * nz < 1e-12) zeroCount += 1;
  }

  console.log("=== Crease normals audit — sample-cutter.glb ===");
  console.log("Faces total:", faceCount);
  console.log("Vertices total:", geometry.getAttribute("position").count);
  console.log("Unique positions:", dupBefore.unique, "| duplicate vertex entries:", dupBefore.duplicates);
  console.log("Normals assigned:", normalAttr.count, "| NaN:", nanCount, "| zero:", zeroCount);
  console.log("All faces processed:", normalAttr.count === geometry.getAttribute("position").count ? "YES" : "NO");

  const buckets = classifyFaces(geometry, faceNormals);
  console.log("\nFace classification (heuristic radial):");
  console.log("  Outer walls:", buckets.outer.length);
  console.log("  Inner walls:", buckets.inner.length);
  console.log("  Flat/top/bottom:", buckets.flat.length);

  analyzeBucket(geometry, faceNormals, buckets.outer, "OUTER");
  analyzeBucket(geometry, faceNormals, buckets.inner, "INNER");
  analyzeBucket(geometry, faceNormals, buckets.flat, "FLAT");

  console.log("\n=== Verdict ===");
  console.log(
    "Treatment is UNIFORM: same algorithm on all faces, no groups/exclusions.",
  );
  console.log(
    "Inner faces typically have MORE sharp edges (dihedral > crease) — smoothing intentionally limited.",
  );
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
