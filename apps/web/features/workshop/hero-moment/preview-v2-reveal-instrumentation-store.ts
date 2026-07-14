export interface PreviewV2RevealInstrumentation {
  enabled: boolean;
  elapsedMs: number;
  phase: string;
  revealT: number;
  scaleY: number;
  opacity: number;
  liftY: number;
  liftZ: number;
  pitchDeg: number;
  yawDeg: number;
  rollDeg: number;
  finalPitchDeg: number;
  finalYawDeg: number;
  finalRollDeg: number;
  presentationPitchDeg: number;
  presentationYawDeg: number;
  presentationRollDeg: number;
  presentationT: number;
  bandT: number;
  orbitEnabled: boolean;
  armed: boolean;
  validationMode: string;
  revealTestState: string;
  playbackSpeed: number;
}

let snapshot: PreviewV2RevealInstrumentation | null = null;
const listeners = new Set<() => void>();

export function publishPreviewV2RevealInstrumentation(
  next: PreviewV2RevealInstrumentation,
): void {
  snapshot = next;
  for (const listener of listeners) listener();
}

export function getPreviewV2RevealInstrumentation(): PreviewV2RevealInstrumentation | null {
  return snapshot;
}

export function subscribePreviewV2RevealInstrumentation(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
