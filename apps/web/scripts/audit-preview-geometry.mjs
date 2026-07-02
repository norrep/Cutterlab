/**
 * Vérifie que sample-cutter.stl est présent et chargeable.
 * Usage : node apps/web/scripts/audit-preview-geometry.mjs
 */
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { mergeVertices } from "three/examples/jsm/utils/BufferGeometryUtils.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const stlPath = join(__dirname, "../public/preview/sample-cutter.stl");

if (!existsSync(stlPath)) {
  console.error("Missing:", stlPath);
  console.error("Run: python scripts/generate_preview_sample.py");
  process.exit(1);
}

const buffer = readFileSync(stlPath);
const geo = mergeVertices(new STLLoader().parse(buffer.buffer));
geo.computeVertexNormals();
geo.computeBoundingBox();
const b = geo.boundingBox;
const verts = geo.getAttribute("position")?.count ?? 0;

console.log("=== sample-cutter.stl audit ===");
console.log("File size:", buffer.length, "bytes");
console.log("Vertices:", verts);
if (b) {
  console.log("BBox min:", b.min.toArray().map((v) => v.toFixed(2)).join(", "));
  console.log("BBox max:", b.max.toArray().map((v) => v.toFixed(2)).join(", "));
}
console.log(verts > 100 ? "PASS" : "FAIL: too few vertices");
