import {
  computeProductionStaticRevealMetrics,
  resolveDevRevealControl,
  resolveMarkerElapsedMs,
} from "./preview-v2-reveal-dev-control";
import { PRODUCTION_STATIC_LEVITATION } from "./production-static-levitation-config";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const T = PRODUCTION_STATIC_LEVITATION;

const freezeHold = resolveDevRevealControl("reveal_live", {
  paused: true,
  scrubProgress: 0,
  replayNonce: 1,
  playbackSpeed: 1,
  freezeMarker: "hold",
});
assert(freezeHold?.manualElapsedMs === T.markers.hold, "hold freeze marker");

const afterCut = computeProductionStaticRevealMetrics(T.cut);
assert(afterCut.scaleY === 1, "no squash after cut");
assert(afterCut.liftZ === 0, "no secondary liftZ");

const hold = computeProductionStaticRevealMetrics(T.hold - 10);
assert(hold.phase === "hold", "hold phase label");
assert(Math.abs(hold.liftY - T.liftY) < 0.001, "stable hold lift");

const finalState = computeProductionStaticRevealMetrics(T.complete);
assert(finalState.orbitEnabled, "orbit at end");

console.log("preview-v2-reveal-dev-control.test.ts — OK");
