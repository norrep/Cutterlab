import assert from "node:assert/strict";
import {
  shouldShowContextualMeasure,
  stepContextualMeasureOpacity,
} from "./animate-contextual-measure-opacity";

assert.equal(shouldShowContextualMeasure(false, 0, 100), false);
assert.equal(shouldShowContextualMeasure(false, 900, 100), true);
assert.equal(shouldShowContextualMeasure(true, 0, 500), true);

assert.equal(stepContextualMeasureOpacity(0, true, 90), 0.5);
assert.equal(stepContextualMeasureOpacity(0.5, true, 90), 1);
assert.equal(stepContextualMeasureOpacity(1, false, 160), 0.5);
assert.equal(stepContextualMeasureOpacity(0.5, false, 160), 0);
assert.equal(stepContextualMeasureOpacity(1, true, 0), 1);

console.log("contextual-measure.test.ts — ok");
