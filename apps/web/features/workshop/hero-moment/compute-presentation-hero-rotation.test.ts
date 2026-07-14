import { computePresentationHeroRotation } from "./compute-presentation-hero-rotation";
import { PRODUCTION_STATIC_LEVITATION } from "./production-static-levitation-config";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const idle = computePresentationHeroRotation({ presentationWeight: 0 });
assert(idle.rotationX === 0 && idle.rotationY === 0, "zero weight returns rest rotation");
assert(idle.finalRotationX === 0 && idle.finalRotationY === 0, "final rotation is rest pose");

const full = computePresentationHeroRotation({ presentationWeight: 1 });
assert(full.rotationY !== 0, "full weight applies yaw offset");
assert(full.rotationX < 0, "full weight applies negative pitch tilt");
assert(
  Math.abs(full.rotationY - full.presentationRotationY) < 0.001,
  "world yaw matches static presentation yaw at full weight",
);
assert(
  Math.abs(full.rotationX - full.presentationRotationX) < 0.001,
  "world pitch matches static presentation pitch at full weight",
);

const flipped = computePresentationHeroRotation({
  presentationWeight: 1,
  workshopRotateY180: true,
});
assert(
  Math.sign(flipped.rotationY) === -Math.sign(full.rotationY),
  "workshop 180° flips yaw sign",
);

const mid = computePresentationHeroRotation({ presentationWeight: 0.5 });
assert(
  Math.abs(mid.rotationY - full.rotationY * 0.5) < 0.001,
  "linear interpolation synced with arc weight",
);

assert(
  full.presentationPitchDeg === PRODUCTION_STATIC_LEVITATION.presentationPitchDeg,
  "presentation pitch matches config",
);
assert(
  full.presentationYawDeg === PRODUCTION_STATIC_LEVITATION.presentationYawDeg,
  "presentation yaw matches config",
);

console.log("compute-presentation-hero-rotation.test.ts — OK");
