import * as THREE from "three";
import {
  createHeroProductMaterial,
  HERO_PRODUCT_DEFAULT_ENABLE_DISCARD,
  HERO_PRODUCT_DEFAULT_SIDE,
  updateHeroProductMaterialUniforms,
} from "@/features/product-viewer/materials/create-hero-product-material";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function triangleCount(geometry: THREE.BufferGeometry): number {
  const position = geometry.getAttribute("position");
  if (!position) return 0;
  return Math.floor(position.count / 3);
}

const geometry = new THREE.BoxGeometry(1.2, 0.4, 0.8);
const facesBefore = triangleCount(geometry);
const positionCountBefore = geometry.getAttribute("position").count;
const indexCountBefore = geometry.getIndex()?.count ?? 0;

const material = createHeroProductMaterial({
  plaColor: "#f5f5f0",
  functionalColor: "#c5ef00",
  bandTopY: 0.35,
  bandBottomY: 0.32,
  revealMinY: 0,
  revealMaxY: 0.4,
});

const facesAfter = triangleCount(geometry);
const positionCountAfter = geometry.getAttribute("position").count;
const indexCountAfter = geometry.getIndex()?.count ?? 0;

assert(facesBefore === facesAfter, "hero material — face count inchangé");
assert(
  positionCountBefore === positionCountAfter,
  "hero material — position attribute inchangé",
);
assert(indexCountBefore === indexCountAfter, "hero material — index buffer inchangé");

assert(
  HERO_PRODUCT_DEFAULT_ENABLE_DISCARD === false,
  "production default — enableDiscard false",
);
assert(HERO_PRODUCT_DEFAULT_SIDE === THREE.FrontSide, "production default — FrontSide");

updateHeroProductMaterialUniforms(material, {
  revealT: 0.5,
  functionalColorT: 1,
});

assert(material.side === THREE.FrontSide, "matériau production — FrontSide");
assert(material.customProgramCacheKey().includes("solid"), "cache key — pas de discard prod");

const discardMaterial = createHeroProductMaterial({
  plaColor: "#f5f5f0",
  functionalColor: "#c5ef00",
  bandTopY: 0.35,
  bandBottomY: 0.32,
  revealMinY: 0,
  revealMaxY: 0.4,
  enableDiscard: true,
});

assert(
  discardMaterial.customProgramCacheKey().includes("discard"),
  "mode dev hero_current — discard explicite uniquement",
);

console.log("create-hero-product-material.test.ts — OK");
