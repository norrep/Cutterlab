import * as THREE from "three";
import { updateStaticProductionMaterialUniforms } from "@/features/product-viewer/materials/create-static-production-material";

const CUTTING_MESH_NAMES = [
  "ProductModelCuttingEdge",
  "ProductModelMesh",
  "ProductModelHeroProduct",
  "ProductModelProduct",
  "ProductModelProductionProduct",
];
const RIB_NAME_PREFIX = "ProductModelRib_";

function findCuttingMesh(group: THREE.Object3D): THREE.Mesh | undefined {
  for (const name of CUTTING_MESH_NAMES) {
    const mesh = group.getObjectByName(name) as THREE.Mesh | undefined;
    if (mesh) return mesh;
  }
  return undefined;
}

/** Pose repos identique à la preview manipulable (fin d'animation). */
export function snapHeroMomentRestPose(
  modelGroup: THREE.Group | null,
  extrudeGroup: THREE.Group | null,
  accessoriesGroup: THREE.Group | null,
  singleProduct = false,
): void {
  if (modelGroup) {
    modelGroup.position.y = 0;
    modelGroup.position.z = 0;
    modelGroup.rotation.set(0, 0, 0);
  }

  if (extrudeGroup) {
    extrudeGroup.visible = true;
    extrudeGroup.scale.set(1, 1, 1);
    extrudeGroup.position.y = 0;
    const cuttingScale = extrudeGroup.getObjectByName("ProductModelCuttingScale");
    if (cuttingScale) {
      cuttingScale.scale.set(1, 1, 1);
      cuttingScale.position.set(0, 0, 0);
    }
    const cutting = findCuttingMesh(extrudeGroup);
    if (cutting) {
      cutting.visible = true;
      cutting.scale.set(1, 1, 1);
      cutting.position.set(0, 0, 0);
      if (singleProduct && cutting.material instanceof THREE.MeshStandardMaterial) {
        cutting.material.opacity = 1;
        cutting.material.transparent = false;
        cutting.material.depthWrite = true;
        const shader = cutting.material.userData.shader as
          | { uniforms: Record<string, { value: number }> }
          | undefined;
        if (shader?.uniforms.uRevealT) shader.uniforms.uRevealT.value = 1;
        if (shader?.uniforms.uFunctionalColorT) shader.uniforms.uFunctionalColorT.value = 1;
        updateStaticProductionMaterialUniforms(cutting.material, {
          functionalBandMix: 1,
        });
      } else if (cutting.material instanceof THREE.MeshStandardMaterial) {
        cutting.material.opacity = 1;
        cutting.material.transparent = false;
        cutting.material.depthWrite = true;
        updateStaticProductionMaterialUniforms(cutting.material, {
          functionalBandMix: 1,
        });
      }
    }
    extrudeGroup.traverse((child) => {
      if (child instanceof THREE.Mesh && child.name.endsWith("CuttingZone")) {
        child.visible = true;
        child.scale.set(1, 1, 1);
        child.position.set(0, 0, 0);
      }
    });
  }

  if (accessoriesGroup) {
    accessoriesGroup.visible = true;
    accessoriesGroup.position.set(0, 0, 0);
    accessoriesGroup.scale.set(1, 1, 1);
    accessoriesGroup.traverse((child) => {
      if (!(child instanceof THREE.Mesh)) return;
      child.visible = true;
      child.scale.set(1, 1, 1);
      child.position.set(0, 0, 0);
    });
  }
}

export function collectRibMeshes(group: THREE.Object3D): THREE.Mesh[] {
  const ribs: THREE.Mesh[] = [];
  group.traverse((child) => {
    if (child instanceof THREE.Mesh && child.name.startsWith(RIB_NAME_PREFIX)) {
      ribs.push(child);
    }
  });
  return ribs.sort((a, b) => a.name.localeCompare(b.name));
}
