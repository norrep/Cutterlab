import { VIEWER_LIGHTING } from "@/features/product-viewer/config/viewer-config";

/**
 * Éclairage studio photographique — key chaude latérale, fill légère, rim discrète.
 * Réglages dans viewer-config.ts → VIEWER_LIGHTING.
 */
export function LightingRig() {
  const { ambient, key, fill, rim, hemisphere } = VIEWER_LIGHTING;

  return (
    <>
      <ambientLight intensity={ambient.intensity} color={ambient.color} />

      <directionalLight
        position={[...key.position]}
        intensity={key.intensity}
        color={key.color}
      />

      <directionalLight
        position={[...fill.position]}
        intensity={fill.intensity}
        color={fill.color}
      />

      <directionalLight
        position={[...rim.position]}
        intensity={rim.intensity}
        color={rim.color}
      />

      <hemisphereLight
        args={[hemisphere.sky, hemisphere.ground, hemisphere.intensity]}
      />
    </>
  );
}
