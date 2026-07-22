import {
  buildContourWorkerPayload,
  parseWorkshopCleanBody,
} from "@/lib/workshop-clean-payload";
import {
  choicesFromTopologyDecision,
  type TopologyDecision,
} from "@/features/import/topology-decision";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const PERSON_TOPOLOGY: TopologyDecision = {
  decision: "confirm_components",
  confidence: 0.4,
  reasons: ["bridge_suggested"],
  proposals: [
    {
      contourId: "c-outer",
      geometricRole: "outer",
      proposedIntent: "cut",
      proposedActive: true,
      confidence: 0.9,
    },
    {
      contourId: "c-path-1",
      geometricRole: "separate_component",
      proposedIntent: "cut",
      proposedActive: false,
      confidence: 0.8,
    },
  ],
  proposedComponentMode: "single_tool",
  proposedConnection: "bridge_suggested",
  bridgePairIds: ["c-outer", "c-path-1"],
  needsUserConfirmation: true,
  sourceFingerprint: "fp-person-bridge",
};

function testChoicesFromPersonTopologyUsesBridgePair(): void {
  const choices = choicesFromTopologyDecision(PERSON_TOPOLOGY);
  assert(choices.componentMode === "single_tool", "person silhouette bridges to single tool");
  assert(
    choices.connectionGroup?.join(",") === "c-outer,c-path-1",
    "connectionGroup from bridgePairIds",
  );
  assert(choices.keptComponentIds === null, "single_tool clears keptComponentIds");
  assert(choices.sourceFingerprint === "fp-person-bridge", "fingerprint forwarded");
}

function testParseWorkshopCleanBodyForwardsChoicesToCli(): void {
  const choices = choicesFromTopologyDecision(PERSON_TOPOLOGY);
  const parsed = parseWorkshopCleanBody({
    sessionId: "sess-topo",
    widthMm: 80,
    productType: "cutter",
    userTopologyChoices: choices,
  });
  assert(!("error" in parsed), "body parses");
  const choicesArgIndex = parsed.cliArgs.indexOf("--user-topology-choices");
  assert(choicesArgIndex >= 0, "CLI receives --user-topology-choices");
  const raw = parsed.cliArgs[choicesArgIndex + 1];
  const forwarded = JSON.parse(raw) as typeof choices;
  assert(forwarded.componentMode === "single_tool", "CLI JSON mode");
  assert(forwarded.connectionGroup?.[0] === "c-outer", "CLI JSON bridge");
}

function testContourWorkerPayloadForwardsChoices(): void {
  const choices = choicesFromTopologyDecision(PERSON_TOPOLOGY);
  const parsed = parseWorkshopCleanBody({
    sessionId: "sess-topo",
    widthMm: 80,
    userTopologyChoices: choices,
  });
  assert(!("error" in parsed), "body parses");
  const payload = buildContourWorkerPayload(parsed, {}, 3, choices);
  assert(payload.revision === 3, "revision preserved");
  assert(payload.userTopologyChoices?.sourceFingerprint === "fp-person-bridge", "worker payload");
}

function testParseWithoutChoicesOmitsCliFlag(): void {
  const parsed = parseWorkshopCleanBody({
    sessionId: "sess-plain",
    widthMm: 80,
  });
  assert(!("error" in parsed), "body parses");
  assert(!parsed.cliArgs.includes("--user-topology-choices"), "no flag without choices");
}

void Promise.all([
  Promise.resolve().then(testChoicesFromPersonTopologyUsesBridgePair),
  Promise.resolve().then(testParseWorkshopCleanBodyForwardsChoicesToCli),
  Promise.resolve().then(testContourWorkerPayloadForwardsChoices),
  Promise.resolve().then(testParseWithoutChoicesOmitsCliFlag),
]).then(() => {
  console.info("reprocess-topology-payload.test.ts OK");
});
