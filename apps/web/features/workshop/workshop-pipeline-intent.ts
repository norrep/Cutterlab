/** Pure helpers — scheduling intent du pipeline correction (testables). */

export function isContourIntentStale(
  intentRev: number,
  currentRev: number,
): boolean {
  return intentRev < currentRev;
}

export function shouldRunDebouncedContour(
  scheduledRev: number,
  currentRev: number,
): boolean {
  return scheduledRev >= currentRev;
}

export function shouldApplyGenerateResult(
  generateRev: number,
  currentRev: number,
): boolean {
  return generateRev === currentRev;
}
