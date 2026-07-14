import {
  isContourIntentStale,
  shouldApplyGenerateResult,
  shouldRunDebouncedContour,
} from "./workshop-pipeline-intent";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

assert(isContourIntentStale(1, 2), "stale when intent < current");
assert(!isContourIntentStale(2, 2), "fresh when intent === current");
assert(shouldRunDebouncedContour(2, 2), "debounce runs at same rev");
assert(!shouldRunDebouncedContour(1, 2), "debounce skipped when superseded");
assert(shouldApplyGenerateResult(2, 2), "generate applies at same rev");
assert(!shouldApplyGenerateResult(1, 2), "generate ignored when superseded");

console.info("workshop-pipeline-intent.test.ts OK");
