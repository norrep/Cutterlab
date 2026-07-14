import { easeOutQuint } from "./hero-moment-config";
import {
  computePresentationArcWeight,
  computeProductionStaticLevitationState,
} from "./compute-production-static-levitation-state";
import { computePresentationHeroRotation } from "./compute-presentation-hero-rotation";
import { PRODUCTION_STATIC_LEVITATION } from "./production-static-levitation-config";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const T = PRODUCTION_STATIC_LEVITATION;

const beforeCut = computeProductionStaticLevitationState(T.cut - 1);
assert(beforeCut.revealT === 0, "before cut mesh hidden");

const atCut = computeProductionStaticLevitationState(T.cut);
assert(atCut.revealT === 1, "jump cut opaque");
assert(atCut.liftY === 0, "no lift at cut instant");
assert(atCut.presentationT === 0, "no rotation at cut");
assert(atCut.extrudeScaleY === 1, "no squash at cut");

const impulse = computeProductionStaticLevitationState(T.markers.impulse_end);
assert(impulse.liftY > atCut.liftY, "impulse rises energetically");

const apex = computeProductionStaticLevitationState(T.markers.apex);
assert(apex.presentationT === 1, "rotation complete at apex");
assert(Math.abs(apex.liftY - T.liftY) < 0.001, "lift at peak at apex");
const apexRot = computePresentationHeroRotation({ presentationWeight: 1 });
assert(
  Math.abs(apex.flightRotationY - apexRot.rotationY) < 0.0001,
  "apex rotation equals presentation offset",
);

const holdMid = computeProductionStaticLevitationState(T.apex + 100);
const holdLate = computeProductionStaticLevitationState(T.hold - 1);
assert(Math.abs(holdMid.liftY - T.liftY) < 0.0001, "hold is perfectly stable");
assert(Math.abs(holdMid.presentationT - 1) < 0.0001, "hold keeps presentation");
assert(
  Math.abs(holdMid.flightRotationX - holdLate.flightRotationX) < 0.0001,
  "hold has zero rotation drift",
);

const returnStart = computeProductionStaticLevitationState(T.hold + 1);
assert(returnStart.liftY < T.liftY, "return arc begins immediately after hold");

const finalState = computeProductionStaticLevitationState(T.complete);
assert(finalState.liftY === 0, "final lift zero");
assert(finalState.presentationT === 0, "final rotation reset");
assert(finalState.interactionEnabled, "orbit at end");

for (let ms = T.apex; ms < T.hold; ms += 5) {
  const s = computeProductionStaticLevitationState(ms);
  assert(
    Math.abs(s.liftY - T.liftY) < 0.0001,
    `no vibration during hold at ${ms}ms`,
  );
}

const arcMid = computePresentationArcWeight(T.cut + (T.apex - T.cut) * 0.5);
assert(
  arcMid > easeOutQuint(0.3) && arcMid < easeOutQuint(0.7),
  "single easeOutQuint drives arc",
);

const bandStart = T.cut + (T.apex - T.cut) * T.functionalBandStartFraction;
assert(
  T.functionalBandStartFraction <= 0.25,
  "functional band starts early in presentation arc",
);
const beforeBand = computeProductionStaticLevitationState(bandStart - 1);
assert(beforeBand.functionalColorT === 0, "band off before bandStart");
const midBand = computeProductionStaticLevitationState(
  bandStart + (T.apex - bandStart) * 0.5,
);
assert(
  midBand.functionalColorT > 0 && midBand.functionalColorT < 1,
  "band ramps between bandStart and apex",
);
const atApexBand = computeProductionStaticLevitationState(T.markers.apex);
assert(atApexBand.functionalColorT === 1, "band fully on at apex");

console.log("compute-production-static-levitation-state.test.ts — OK");
