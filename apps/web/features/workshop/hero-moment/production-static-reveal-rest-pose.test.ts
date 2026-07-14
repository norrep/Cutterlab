import { readFileSync } from "node:fs";
import { computeProductionStaticLevitationState } from "@/features/workshop/hero-moment/compute-production-static-levitation-state";
import { PRODUCTION_STATIC_LEVITATION } from "@/features/workshop/hero-moment/production-static-levitation-config";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const complete = computeProductionStaticLevitationState(PRODUCTION_STATIC_LEVITATION.complete);
assert(complete.liftY === 0, "reveal final — liftY = 0");
assert(complete.presentationT === 0, "reveal final — presentation reset");

const rigSource = readFileSync(
  new URL("../../workshop/hero-moment/HeroMomentRig.tsx", import.meta.url),
  "utf8",
);
assert(
  rigSource.includes("root.position.y = state.liftY") &&
    rigSource.includes("state.flightRotationX") &&
    rigSource.includes("extrude.scale.set(1, 1, 1)"),
  "packshot arc — positionY + rotation only",
);
assert(!rigSource.includes("computeCameraFacingHeroRotation"), "no camera-relative rotation");
assert(!rigSource.includes("computeAmbientFloat"), "no ambient float in rig");

console.log("production-static-reveal-rest-pose.test.ts — OK");
