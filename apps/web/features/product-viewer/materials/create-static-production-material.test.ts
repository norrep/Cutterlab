import { readFileSync } from "node:fs";
import * as THREE from "three";
import { createStaticProductionMaterial } from "@/features/product-viewer/materials/create-static-production-material";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const material = createStaticProductionMaterial({
  functionalColor: "#c5ef00",
  functionalBandStart: 1.25,
  functionalBandEnd: 1.5,
});
assert(material.side === THREE.DoubleSide, "matériau statique — DoubleSide");

const uniforms = material.userData.functionalBandUniforms as Record<
  string,
  { value: unknown }
>;
assert(uniforms.uFunctionalBandStart.value === 1.25, "uniform start présent");
assert(uniforms.uFunctionalBandEnd.value === 1.5, "uniform end présent");

const shader = {
  uniforms: {},
  vertexShader: "#include <begin_vertex>\n#include <worldpos_vertex>",
  fragmentShader: "#include <roughnessmap_fragment>\n#include <color_fragment>",
} as Parameters<typeof material.onBeforeCompile>[0];
material.onBeforeCompile(shader, {} as THREE.WebGLRenderer);
assert(!shader.fragmentShader.includes("discard"), "shader statique sans discard");
assert(
  shader.fragmentShader.includes("uFunctionalBandStart") &&
    shader.fragmentShader.includes("uFunctionalBandEnd"),
  "shader reçoit les bornes de bande",
);
assert(
  shader.fragmentShader.includes("diffuseColor.rgb = mix"),
  "bande limitée à un mélange de couleur",
);

const productModelSource = readFileSync(
  new URL("../model/ProductModel.tsx", import.meta.url),
  "utf8",
);
const staticMeshSource = productModelSource.match(
  /function StaticProductionMesh[\s\S]*?function SingleProductMesh/,
)?.[0];
assert(staticMeshSource != null, "chemin StaticProductionMesh présent");
assert(
  (staticMeshSource.match(/<mesh[\s>]/g) ?? []).length === 1,
  "production statique conserve un seul mesh",
);
assert(
  productModelSource.includes("geometry={productionStaticMesh.product}"),
  "production statique conserve la géométrie normalisée existante",
);
assert(
  productModelSource.includes("descriptor.bandBottomPreviewZ") &&
    productModelSource.includes("descriptor.bandTopPreviewZ") &&
    productModelSource.includes("productionStaticMesh.unitsPerMm"),
  "bornes manifest converties dans l'espace viewer",
);

console.log("create-static-production-material.test.ts — OK");
