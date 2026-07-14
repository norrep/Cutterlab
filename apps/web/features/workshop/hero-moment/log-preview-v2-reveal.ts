import type { PreviewV2RevealInstrumentation } from "@/features/workshop/hero-moment/preview-v2-reveal-instrumentation-store";

let lastLogAt = 0;

export function logPreviewV2Reveal(
  payload: PreviewV2RevealInstrumentation,
  force = false,
): void {
  if (process.env.NODE_ENV !== "development") return;
  const now = performance.now();
  if (!force && now - lastLogAt < 250) return;
  lastLogAt = now;
  console.info("[preview-v2-reveal]", {
    enabled: payload.enabled,
    elapsedMs: Math.round(payload.elapsedMs),
    phase: payload.phase,
    opacity: payload.opacity,
    scaleY: payload.scaleY,
    liftY: Number(payload.liftY.toFixed(4)),
    liftZ: Number(payload.liftZ.toFixed(4)),
    pitch: Number(payload.pitchDeg.toFixed(2)),
    yaw: Number(payload.yawDeg.toFixed(2)),
    roll: Number(payload.rollDeg.toFixed(2)),
    presentationPitch: payload.presentationPitchDeg,
    presentationYaw: payload.presentationYawDeg,
    presentationT: Number(payload.presentationT.toFixed(4)),
    bandT: Number(payload.bandT.toFixed(4)),
    orbitEnabled: payload.orbitEnabled,
    playbackSpeed: payload.playbackSpeed,
  });
}
