import {
  hydrateMaterialIntent,
  legacyUseCaseToMaterialIntent,
  LEGACY_WORKSHOP_VOCABULARY,
  MATERIAL_INTENT_OPTIONS,
} from "./workshop-types";
import { parseCompanionRequestBody, parseWorkshopCleanBody } from "@/lib/workshop-clean-payload";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

assert(MATERIAL_INTENT_OPTIONS.length === 4, "four material cards");
assert(
  MATERIAL_INTENT_OPTIONS.map((option) => option.label).join("|") ===
    "Argile|Pâte alimentaire|Pâte créative|Argile polymère",
  "material labels match MaterialIntent doc",
);
assert(
  MATERIAL_INTENT_OPTIONS[1]?.subtitle.includes("Biscuits"),
  "food dough subtitle present",
);
assert(MATERIAL_INTENT_OPTIONS.every((option) => option.emoji.length > 0), "material emojis present");

assert(legacyUseCaseToMaterialIntent("ceramic") === "clay", "legacy ceramic → clay");
assert(hydrateMaterialIntent({ useCase: "pastry" }) === "food_dough", "hydrate from useCase");
assert(hydrateMaterialIntent({ materialIntent: "polymer_clay" }) === "polymer_clay", "hydrate intent");

const companionBody = parseCompanionRequestBody({
  widthMm: 82,
  productType: "cutter",
  materialIntent: "creative_dough",
});
assert(companionBody.materialIntent === "creative_dough", "companion route receives materialIntent");

const generateArgs = parseWorkshopCleanBody({
  sessionId: "test-session",
  widthMm: 82,
  materialIntent: "clay",
});
assert(!("error" in generateArgs), "generate body parses");
assert(
  generateArgs.cliArgs.includes("--material-intent") &&
    generateArgs.cliArgs.includes("clay"),
  "generate CLI receives material_intent",
);

const legacySnippet = LEGACY_WORKSHOP_VOCABULARY.join(" ");
assert(!legacySnippet.includes("Que souhaitez-vous découper"), "legacy list excludes new question");
assert(legacySnippet.includes("Céramique"), "legacy vocabulary tracked for removal");

for (const option of MATERIAL_INTENT_OPTIONS) {
  for (const legacy of LEGACY_WORKSHOP_VOCABULARY) {
    assert(option.label !== legacy, `label must not be legacy: ${legacy}`);
  }
}
assert(
  !MATERIAL_INTENT_OPTIONS.some((option) => option.label === "Autre usage"),
  "no Autre usage card",
);

console.info("workshop-material-intent.test.ts OK");
