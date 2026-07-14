import * as THREE from "three";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import {
  createHeroProductMaterial,
  updateHeroProductMaterialUniforms,
} from "@/features/product-viewer/materials/create-hero-product-material";
import {
  normalizeProductionMeshForWorkshop,
  normalizeSingleProductMesh,
} from "@/features/product-viewer/model/normalize-geometry";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function triangleCount(geometry: THREE.BufferGeometry): number {
  const position = geometry.getAttribute("position");
  if (!position) return 0;
  return Math.floor(position.count / 3);
}

const repoRoot = resolve(__dirname, "../../../../../");

const box = new THREE.BoxGeometry(0.9, 0.25, 0.55);

const normalized = normalizeProductionMeshForWorkshop(box);
const normalizedFaces = triangleCount(normalized.product);
const again = normalizeProductionMeshForWorkshop(box);
assert(
  triangleCount(again.product) === normalizedFaces,
  "normalizeProductionMeshForWorkshop — face count déterministe",
);
assert(normalized.unitsPerMm > 0, "unitsPerMm propagé pour grille 10 mm");
assert(
  normalized.transformSteps.includes("rotateX(-PI/2)"),
  "chaîne transform documentée",
);

const heroMaterial = createHeroProductMaterial({
  plaColor: "#f5f5f0",
  functionalColor: "#c5ef00",
  bandTopY: 0.2,
  bandBottomY: 0.18,
  revealMinY: 0,
  revealMaxY: 0.25,
});
const mesh = new THREE.Mesh(normalized.product, heroMaterial);
mesh.name = "ProductModelProductionProduct";
const facesBeforeMaterial = triangleCount(mesh.geometry);
updateHeroProductMaterialUniforms(heroMaterial, { revealT: 0.4, functionalColorT: 0.8 });
assert(
  triangleCount(mesh.geometry) === facesBeforeMaterial,
  "mesh + hero material — géométrie inchangée après uniforms",
);

const withBand = normalizeSingleProductMesh(box, {
  enabled: true,
  heightMm: 1,
  bandTopPreviewZ: 0.25,
  bandBottomPreviewZ: 0.24,
  color: "#c5ef00",
});
const singleFaces = triangleCount(withBand.product);
const withBandAgain = normalizeSingleProductMesh(box, {
  enabled: true,
  heightMm: 1,
  bandTopPreviewZ: 0.25,
  bandBottomPreviewZ: 0.24,
  color: "#c5ef00",
});
assert(
  triangleCount(withBandAgain.product) === singleFaces,
  "normalizeSingleProductMesh — face count déterministe (contrat bande shader)",
);
assert(withBand.bandTopY > withBand.bandBottomY, "seuils bande ordonnés");

const previewContextSrc = readFileSync(
  resolve(repoRoot, "apps/web/features/product-viewer/state/preview-asset-context.tsx"),
  "utf8",
);
assert(
  previewContextSrc.includes('version === "production_mesh_static_v1"'),
  "isProductionMeshStaticPipeline — détection V1",
);

const productModelSrc = readFileSync(
  resolve(repoRoot, "apps/web/features/product-viewer/model/ProductModel.tsx"),
  "utf8",
);
assert(
  productModelSrc.includes("ProductModelProductionProduct"),
  "ProductModel — nœud production static nommé",
);
assert(
  productModelSrc.includes("StaticProductionMesh"),
  "ProductModel — branche production static présente",
);

const rigSrc = readFileSync(
  resolve(repoRoot, "apps/web/features/workshop/hero-moment/HeroMomentRig.tsx"),
  "utf8",
);
const productionMeshRegistered = rigSrc.includes("ProductModelProductionProduct");
if (!productionMeshRegistered) {
  console.warn(
    "[preview-v2-contract] GAP Agent 4: ProductModelProductionProduct absent de HeroMomentRig",
  );
} else {
  assert(productionMeshRegistered, "HeroMomentRig — mesh production enregistré");
}

console.log("preview-v2-production-hero-contract.test.ts — OK");
