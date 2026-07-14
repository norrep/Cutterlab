import { PRODUCTION_STATIC_LEVITATION } from "@/features/workshop/hero-moment/production-static-levitation-config";

const DEG = Math.PI / 180;

export interface PresentationHeroRotationInput {
  presentationWeight: number;
  workshopRotateY180?: boolean;
}

export interface PresentationHeroRotationResult {
  rotationX: number;
  rotationY: number;
  rotationZ: number;
  finalRotationX: number;
  finalRotationY: number;
  finalRotationZ: number;
  presentationRotationX: number;
  presentationRotationY: number;
  presentationRotationZ: number;
  presentationPitchDeg: number;
  presentationYawDeg: number;
  presentationRollDeg: number;
}

/** Offset artistique statique — pas de recalcul caméra. */
export function computePresentationHeroRotation(
  input: PresentationHeroRotationInput,
): PresentationHeroRotationResult {
  const T = PRODUCTION_STATIC_LEVITATION;
  const w = Math.min(1, Math.max(0, input.presentationWeight));
  const yawSign = input.workshopRotateY180 ? -1 : 1;

  const finalRotationX = 0;
  const finalRotationY = 0;
  const finalRotationZ = 0;

  const presentationRotationX = T.presentationPitchDeg * DEG;
  const presentationRotationY = T.presentationYawDeg * DEG * yawSign;
  const presentationRotationZ = T.presentationRollDeg * DEG;

  return {
    rotationX: presentationRotationX * w,
    rotationY: presentationRotationY * w,
    rotationZ: presentationRotationZ * w,
    finalRotationX,
    finalRotationY,
    finalRotationZ,
    presentationRotationX,
    presentationRotationY,
    presentationRotationZ,
    presentationPitchDeg: T.presentationPitchDeg,
    presentationYawDeg: T.presentationYawDeg * yawSign,
    presentationRollDeg: T.presentationRollDeg,
  };
}
