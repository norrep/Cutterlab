import * as THREE from "three";
import { createStaticProductionMaterial } from "@/features/product-viewer/materials/create-static-production-material";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const material = createStaticProductionMaterial();
assert(material.side === THREE.DoubleSide, "matériau statique — DoubleSide");

console.log("create-static-production-material.test.ts — OK");
