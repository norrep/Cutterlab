import { BLADE_POSITION_OPTIONS } from "./BladePositionField";
import { DEFAULT_WORKSHOP_CLEANING } from "./import-workshop-drawing";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

assert(BLADE_POSITION_OPTIONS.length === 3, "three blade position options");
assert(
  BLADE_POSITION_OPTIONS[0]?.label === "Bord extérieur de la lame",
  "outside label",
);
assert(
  BLADE_POSITION_OPTIONS[1]?.label === "Centre de la lame",
  "center label",
);
assert(BLADE_POSITION_OPTIONS[1]?.value === "center", "center maps to contour center");
assert(BLADE_POSITION_OPTIONS[1]?.recommended === true, "center recommended");
assert(BLADE_POSITION_OPTIONS[2]?.value === "inside", "inside maps to contour inside");
assert(DEFAULT_WORKSHOP_CLEANING.contourFidelity === "center", "center is default blade position");

console.info("blade-position-field.test.ts OK");
