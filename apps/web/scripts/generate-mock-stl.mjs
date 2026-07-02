/**
 * Génère un STL mock (emporte-pièce feuille) pour la preview Sprint 4.1.
 * Usage unique : node scripts/generate-mock-stl.mjs
 */

import { writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const outputPath = join(__dirname, "../public/preview/mock-cutter.stl");

const SCALE = 40;
const HEIGHT = 12;

const outer = [
  [0, 42],
  [22, 18],
  [14, -32],
  [0, -20],
  [-14, -32],
  [-22, 18],
];

const inner = outer.map(([x, y]) => [x * 0.82, y * 0.82]);

function v([x, y, z]) {
  return `      vertex ${(x / SCALE).toFixed(6)} ${(y / SCALE).toFixed(6)} ${(z / SCALE).toFixed(6)}`;
}

function facet(normal, a, b, c) {
  return [
    `  facet normal ${normal[0].toFixed(6)} ${normal[1].toFixed(6)} ${normal[2].toFixed(6)}`,
    "    outer loop",
    v(a),
    v(b),
    v(c),
    "    endloop",
    "  endfacet",
  ].join("\n");
}

function cross(a, b, c) {
  const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const ac = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  const n = [
    ab[1] * ac[2] - ab[2] * ac[1],
    ab[2] * ac[0] - ab[0] * ac[2],
    ab[0] * ac[1] - ab[1] * ac[0],
  ];
  const len = Math.hypot(...n) || 1;
  return n.map((value) => value / len);
}

function ringWall(loopA, loopB, z0, z1) {
  const facets = [];
  const n = loopA.length;
  for (let i = 0; i < n; i += 1) {
    const j = (i + 1) % n;
    const a0 = [...loopA[i], z0];
    const a1 = [...loopA[j], z0];
    const b1 = [...loopB[j], z1];
    const b0 = [...loopB[i], z1];
    facets.push(facet(cross(a0, a1, b0), a0, a1, b0));
    facets.push(facet(cross(a1, b1, b0), a1, b1, b0));
  }
  return facets;
}

function cap(loopOuter, loopInner, z, normalSign) {
  const facets = [];
  const n = loopOuter.length;
  for (let i = 0; i < n; i += 1) {
    const j = (i + 1) % n;
    const o0 = [...loopOuter[i], z];
    const o1 = [...loopOuter[j], z];
    const i0 = [...loopInner[i], z];
    const i1 = [...loopInner[j], z];
    if (normalSign > 0) {
      facets.push(facet([0, 0, 1], o0, o1, i0));
      facets.push(facet([0, 0, 1], o1, i1, i0));
    } else {
      facets.push(facet([0, 0, -1], o0, i0, o1));
      facets.push(facet([0, 0, -1], o1, i0, i1));
    }
  }
  return facets;
}

const facets = [
  ...ringWall(outer, outer, 0, HEIGHT),
  ...ringWall(inner, inner, 0, HEIGHT),
  ...cap(outer, inner, HEIGHT, 1),
  ...cap(outer, inner, 0, -1),
];

const stl = ["solid mock-cutter", ...facets, "endsolid mock-cutter"].join("\n");
writeFileSync(outputPath, stl, "utf8");
console.log(`Wrote ${outputPath} (${facets.length} facets)`);
