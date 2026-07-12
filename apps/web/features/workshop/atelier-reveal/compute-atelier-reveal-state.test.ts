import { computeAtelierRevealState } from "./compute-atelier-reveal-state";
import { HERO_MOMENT_TIMING } from "@/features/workshop/hero-moment/hero-moment-config";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const off = { showTable: false, gridLevel: 0 };

assert(
  computeAtelierRevealState(0, false, false).showTable === true,
  "hero disabled → plateau visible",
);
assert(
  computeAtelierRevealState(0, false, false).gridLevel === 1,
  "hero disabled → grille pleine",
);

const earlyHero = computeAtelierRevealState(0, true, false);
assert(earlyHero.showTable === off.showTable, "hero early sans interaction → plateau masqué");
assert(earlyHero.gridLevel === off.gridLevel, "hero early sans interaction → grille 0");

const complete = computeAtelierRevealState(
  HERO_MOMENT_TIMING.endPause,
  true,
  false,
);
assert(complete.showTable === true, "hero terminé → plateau visible");
assert(complete.gridLevel === 1, "hero terminé → grille pleine");

console.log("compute-atelier-reveal-state.test.ts — OK");
