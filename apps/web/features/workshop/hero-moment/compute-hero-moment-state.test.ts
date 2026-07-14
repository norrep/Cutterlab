import { computeHeroMomentState } from "./compute-hero-moment-state";
import { PRODUCTION_STATIC_LEVITATION } from "./production-static-levitation-config";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const T = PRODUCTION_STATIC_LEVITATION;

const afterCut = computeHeroMomentState(T.cut, true, true, "production_static");
assert(afterCut.revealT === 1, "opacity full immediately after cut");

const apex = computeHeroMomentState(T.markers.apex, true, true, "production_static");
assert(apex.presentationT === 1, "presentation complete at apex");

const complete = computeHeroMomentState(T.complete, true, true, "production_static");
assert(complete.interactionEnabled, "orbit handoff");
assert(complete.phase === "complete", "completes at 2180ms");
assert(complete.liftY === 0, "rest pose");

console.log("compute-hero-moment-state.test.ts — OK");
