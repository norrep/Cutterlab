import { compactCompanionBenefit, compactCompanionBenefits } from "./cutterlab-companion/companion-compact";
import { buildDecisionConsequenceMessages } from "./cutterlab-companion/companion-consequence";
import {
  companionCopyForPhase,
  padCompanionBenefitSlots,
  resolveCompanionPhase,
} from "./cutterlab-companion/companion-phase";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

assert(
  compactCompanionBenefit("Les petits détails de votre dessin seront préservés.") ===
    "Détails préservés",
  "short blade benefit",
);

const compact = compactCompanionBenefits([
  "Les petits détails de votre dessin seront préservés.",
  "La découpe sera adaptée à l'argile.",
  "Nous avons renforcé votre outil pour mieux supporter la pression.",
]);
assert(compact.length === 3, "max three compact benefits");

assert(
  resolveCompanionPhase({
    hasDrawing: false,
    importStatus: "idle",
    pipelineStatus: "idle",
    previewStale: false,
    hasPreview: false,
    isGenerateBusy: false,
    isContourBusy: false,
  }) === "greeting",
  "greeting before drawing",
);

assert(
  resolveCompanionPhase({
    hasDrawing: true,
    importStatus: "ready",
    pipelineStatus: "generatingPreview",
    previewStale: false,
    hasPreview: true,
    isGenerateBusy: true,
    isContourBusy: false,
  }) === "optimizing",
  "optimizing during generation",
);

assert(
  resolveCompanionPhase({
    hasDrawing: true,
    importStatus: "ready",
    pipelineStatus: "ready",
    previewStale: false,
    hasPreview: true,
    isGenerateBusy: false,
    isContourBusy: false,
  }) === "ready",
  "ready when preview stable",
);

assert(
  resolveCompanionPhase({
    hasDrawing: true,
    importStatus: "ready",
    pipelineStatus: "ready",
    previewStale: true,
    hasPreview: true,
    isGenerateBusy: false,
    isContourBusy: false,
  }) === "optimizing",
  "not ready while preview stale",
);

assert(
  resolveCompanionPhase({
    hasDrawing: true,
    importStatus: "ready",
    pipelineStatus: "idle",
    previewStale: false,
    hasPreview: false,
    isGenerateBusy: false,
    isContourBusy: false,
    materialEngaged: true,
  }) === "material-adapted",
  "material-adapted after material choice",
);

assert(
  companionCopyForPhase("preparing-tool", "cutter").title.includes("emporte-pièce"),
  "tool-specific preparing title",
);
assert(companionCopyForPhase("greeting", "cutter").title === "Bonjour.", "greeting title");
assert(companionCopyForPhase("ready", "cutter").emoji === "✅", "ready emoji");

const slots = padCompanionBenefitSlots(["A", "B"]);
assert(slots.length === 3 && slots[2] === "", "pad benefit slots");

const consequences = buildDecisionConsequenceMessages({
  toolType: "cutter",
  materialIntent: "clay",
  contourFidelity: "inside",
});
assert(consequences.length === 3, "three decision consequences");

console.info("workshop-companion-ui.test.ts OK");
