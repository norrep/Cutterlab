import { PREVIEW_MATERIAL } from "@/features/workshop/preview/preview-config";

export function PreviewProductMaterial() {
  return (
    <meshStandardMaterial
      color={PREVIEW_MATERIAL.color}
      roughness={PREVIEW_MATERIAL.roughness}
      metalness={PREVIEW_MATERIAL.metalness}
      emissive={PREVIEW_MATERIAL.emissive}
      emissiveIntensity={PREVIEW_MATERIAL.emissiveIntensity}
    />
  );
}
