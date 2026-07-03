import * as THREE from "three";

export interface RibGrowProfile {
  minY: number;
}

/** Profil de montée verticale — renforts liés à la lame (depuis le sol). */
export function buildRibGrowProfile(mesh: THREE.Mesh): RibGrowProfile {
  mesh.geometry.computeBoundingBox();
  return { minY: mesh.geometry.boundingBox?.min.y ?? 0 };
}

/** Renfort qui monte verticalement depuis la base, comme l'extrusion de la lame. */
export function applyRibGrow(
  mesh: THREE.Mesh,
  profile: RibGrowProfile,
  progress: number,
  minVisible = 0.025,
): void {
  const t = Math.min(1, Math.max(0, progress));
  if (t <= minVisible) {
    mesh.visible = false;
    return;
  }

  mesh.visible = true;
  const scaleY = Math.max(minVisible, t);
  mesh.scale.set(1, scaleY, 1);
  mesh.position.y = profile.minY * (1 - scaleY);
}
