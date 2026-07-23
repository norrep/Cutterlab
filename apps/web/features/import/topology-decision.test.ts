import {
  buildUserTopologyChoicesForSubmit,
  choicesFromTopologyDecision,
  confirmBlockReason,
  hasAppliedUserTopologyChoices,
  initialUserTopologyChoices,
  isManualCropConfirmed,
  resolveVerifyDrawingSteps,
  shouldOpenVerifyDrawing,
  suggestedBridgePairIds,
  validateUserTopologyChoices,
  type TopologyDecision,
} from "./topology-decision";
import {
  importStepAfterTopology,
  shouldShowImportCropStep,
  shouldShowImportVerifyStep,
} from "./resolve-import-pipeline";
import { createDefaultWorkshopDraft } from "@/features/workshop/workshop-types";
import { DEFAULT_WORKSHOP_CLEANING } from "@/features/workshop/import-workshop-drawing";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function baseTopo(over: Partial<TopologyDecision> = {}): TopologyDecision {
  return {
    decision: "auto",
    confidence: 0.9,
    reasons: ["single_component_clear"],
    proposals: [],
    proposedComponentMode: null,
    proposedConnection: "none",
    bridgePairIds: null,
    needsUserConfirmation: false,
    needsComponentsStep: false,
    needsInteriorsStep: false,
    sourceFingerprint: "fp-base",
    ...over,
  };
}

const person = baseTopo({
  decision: "confirm_components",
  confidence: 0.62,
  reasons: ["possible_head_body_link"],
  proposedComponentMode: "single_tool",
  proposedConnection: "bridge_suggested",
  bridgePairIds: ["c-outer", "c-path-1"],
  needsUserConfirmation: true,
  needsComponentsStep: true,
  sourceFingerprint: "fp-person",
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
});

const abc = baseTopo({
  decision: "confirm_both",
  confidence: 0.55,
  proposedComponentMode: "multiple_shapes",
  proposedConnection: "keep_separate",
  needsUserConfirmation: true,
  needsComponentsStep: true,
  needsInteriorsStep: true,
  sourceFingerprint: "fp-abc",
  proposals: [
    {
      contourId: "c-outer",
      geometricRole: "outer",
      proposedIntent: "cut",
      proposedActive: true,
      confidence: 0.9,
    },
    {
      contourId: "c-hole-0",
      geometricRole: "interior",
      proposedIntent: "cut",
      proposedActive: true,
      confidence: 0.78,
      ownerComponentId: "c-outer",
    },
  ],
});

const explicitBridge = (topology: TopologyDecision) => ({
  ...initialUserTopologyChoices(topology),
  componentMode: "single_tool" as const,
  connectionGroup: [...(topology.bridgePairIds ?? [])],
  keptComponentIds: null,
});

function testNeedsCropFalseNoCropStep(): void {
  assert(
    importStepAfterTopology({
      currentStep: "atelier",
      topology: baseTopo({ needsCrop: false }),
      hasUserChoices: false,
      cleaning: defaultCleaning,
    }) === "atelier",
    "needsCrop=false keeps atelier",
  );
  assert(
    !shouldShowImportCropStep({
      ...createDefaultWorkshopDraft(),
      sourceType: "image",
      importStep: "atelier",
      importStatus: "ready",
      analysisReady: true,
      topologyDecision: baseTopo({ needsCrop: false }),
      cleaning: defaultCleaning,
    }),
    "needsCrop=false hides crop overlay on atelier",
  );
}

function testNeedsCropTrueShowsCrop(): void {
  const cropTopo = baseTopo({
    needsCrop: true,
    proposedCropRect: { x: 0.1, y: 0.1, width: 0.8, height: 0.8 },
    sourceFingerprint: "fp-crop",
  });
  assert(
    importStepAfterTopology({
      currentStep: "atelier",
      topology: cropTopo,
      hasUserChoices: false,
      cleaning: defaultCleaning,
    }) === "crop",
    "needsCrop=true routes to crop",
  );
  assert(
    shouldShowImportCropStep({
      ...createDefaultWorkshopDraft(),
      sourceType: "image",
      importStep: "crop",
      importStatus: "ready",
      analysisReady: true,
      topologyDecision: cropTopo,
      cleaning: defaultCleaning,
    }),
    "needsCrop=true shows crop step",
  );
  assert(
    resolveVerifyDrawingSteps(cropTopo).join(",") === "crop,validate",
    "verify wizard starts with crop sub-step",
  );
  assert(shouldOpenVerifyDrawing(cropTopo), "needsCrop opens verify/crop flow");
}

function testManualCropConfirmedClearsNeedsCropRouting(): void {
  const cropTopo = baseTopo({ needsCrop: true, sourceFingerprint: "fp-crop" });
  const cleaning = {
    ...DEFAULT_WORKSHOP_CLEANING,
    useManualCrop: true,
    manualCrop: { x: 0.2, y: 0.2, width: 0.5, height: 0.5 },
  };
  assert(isManualCropConfirmed(cleaning), "manual crop confirmed helper");
  assert(
    importStepAfterTopology({
      currentStep: "atelier",
      topology: cropTopo,
      hasUserChoices: false,
      cleaning,
    }) === "atelier",
    "confirmed manual crop skips crop step",
  );
}

function testNeedsCropThenTopologyVerify(): void {
  const both = baseTopo({
    ...person,
    needsCrop: true,
    proposedCropRect: { x: 0.15, y: 0.1, width: 0.7, height: 0.8 },
  });
  assert(
    importStepAfterTopology({
      currentStep: "atelier",
      topology: both,
      hasUserChoices: false,
      cleaning: defaultCleaning,
    }) === "verify",
    "needsCrop + topology pending opens verify with embedded crop",
  );
  assert(
    shouldShowImportVerifyStep({
      importStep: "verify",
      importStatus: "ready",
      analysisReady: true,
      topologyDecision: both,
      cleaning: defaultCleaning,
    }),
    "verify visible for crop+topology",
  );
}

const defaultCleaning = {
  ...DEFAULT_WORKSHOP_CLEANING,
  useManualCrop: false,
  manualCrop: null,
};

function testPendingRoutesToVerify(): void {
  assert(
    importStepAfterTopology({
      currentStep: "atelier",
      topology: person,
      hasUserChoices: false,
      cleaning: defaultCleaning,
    }) === "verify",
    "pending topology opens verify",
  );
}

function testNoTopologyUsesHistoricalFlow(): void {
  assert(
    importStepAfterTopology({
      currentStep: "atelier",
      topology: null,
      hasUserChoices: false,
      cleaning: defaultCleaning,
    }) === "atelier",
    "no topology keeps historical atelier flow",
  );
}

function testInitFromProposals(): void {
  const init = initialUserTopologyChoices(abc);
  assert(init.interiorIntents["c-hole-0"] === "cut", "interior init from proposal");
  const bridge = choicesFromTopologyDecision(person);
  assert(bridge.componentMode === "single_tool", "proposed mode preserved");
  assert(bridge.connectionGroup === null, "bridge suggestion does not become connectionGroup");
}

function testBridgeSuggestionIsDisplayOnly(): void {
  assert(
    suggestedBridgePairIds(person)?.join(",") === "c-outer,c-path-1",
    "bridgePairIds exposed as suggestion",
  );
  const submit = buildUserTopologyChoicesForSubmit(
    person,
    initialUserTopologyChoices(person),
  );
  assert(submit.connectionGroup === null, "suggestion alone does not submit connectionGroup");
}

function testKeepIgnoreComponent(): void {
  const draft = initialUserTopologyChoices(abc);
  const submit = buildUserTopologyChoicesForSubmit(abc, {
    ...draft,
    componentMode: "multiple_shapes",
    keptComponentIds: ["c-outer"],
  });
  assert(submit.keptComponentIds?.join(",") === "c-outer", "unchecked component excluded");
}

function testSingleToolRequiresConnection(): void {
  const draft = initialUserTopologyChoices(person);
  assert(
    confirmBlockReason(person, { ...draft, connectionGroup: null }) != null,
    "single_tool without connection blocked",
  );
  assert(validateUserTopologyChoices(person, explicitBridge(person)).ok, "explicit bridge valid");
}

function testMultipleShapesKept(): void {
  const draft = initialUserTopologyChoices(abc);
  const submit = buildUserTopologyChoicesForSubmit(abc, {
    ...draft,
    componentMode: "multiple_shapes",
    keptComponentIds: ["c-outer"],
    connectionGroup: ["c-outer"],
  });
  assert(submit.connectionGroup === null, "multiple_shapes always transmits null connectionGroup");
}

function testFingerprintUnchanged(): void {
  const submit = buildUserTopologyChoicesForSubmit(person, explicitBridge(person));
  assert(submit.sourceFingerprint === "fp-person", "fingerprint preserved");
}

function testExactReprocessPayload(): void {
  const submit = buildUserTopologyChoicesForSubmit(person, explicitBridge(person));
  assert(submit.keptComponentIds === null, "single_tool clears kept");
  assert(
    submit.connectionGroup?.join(",") === "c-outer,c-path-1",
    "explicit link transmitted exactly",
  );
}

function testModeChangeDoesNotSilentlyAcceptSuggestion(): void {
  const draft = initialUserTopologyChoices(person);
  assert(
    confirmBlockReason(person, {
      ...draft,
      componentMode: "single_tool",
      connectionGroup: null,
    }) != null,
    "single_tool after mode change blocked without re-confirm",
  );
  const submit = buildUserTopologyChoicesForSubmit(person, {
    ...draft,
    componentMode: "single_tool",
    connectionGroup: null,
  });
  assert(submit.connectionGroup === null, "mode change does not submit old suggestion");
}

function testSuccessAtelierAfterChoices(): void {
  assert(
    importStepAfterTopology({
      currentStep: "verify",
      topology: person,
      hasUserChoices: true,
      cleaning: defaultCleaning,
    }) === "atelier",
    "confirmed choices go to atelier",
  );
}

function testObsoleteFingerprintBlocked(): void {
  assert(
    !validateUserTopologyChoices(person, {
      ...explicitBridge(person),
      sourceFingerprint: "stale",
    }).ok,
    "obsolete fingerprint rejected",
  );
}

function testBusinessErrorStayVerify(): void {
  assert(
    shouldShowImportVerifyStep({
      importStep: "verify",
      importStatus: "ready",
      analysisReady: true,
      topologyDecision: person,
      cleaning: defaultCleaning,
    }),
    "verify visible while on verify step",
  );
}

function testTopologyObjectNotMutated(): void {
  const frozen = structuredClone(person);
  void choicesFromTopologyDecision(person);
  assert(JSON.stringify(person) === JSON.stringify(frozen), "topologyDecision not mutated");
}

void Promise.all([
  Promise.resolve().then(testNeedsCropFalseNoCropStep),
  Promise.resolve().then(testNeedsCropTrueShowsCrop),
  Promise.resolve().then(testManualCropConfirmedClearsNeedsCropRouting),
  Promise.resolve().then(testNeedsCropThenTopologyVerify),
  Promise.resolve().then(testPendingRoutesToVerify),
  Promise.resolve().then(testNoTopologyUsesHistoricalFlow),
  Promise.resolve().then(testInitFromProposals),
  Promise.resolve().then(testBridgeSuggestionIsDisplayOnly),
  Promise.resolve().then(testKeepIgnoreComponent),
  Promise.resolve().then(testSingleToolRequiresConnection),
  Promise.resolve().then(testMultipleShapesKept),
  Promise.resolve().then(testFingerprintUnchanged),
  Promise.resolve().then(testExactReprocessPayload),
  Promise.resolve().then(testModeChangeDoesNotSilentlyAcceptSuggestion),
  Promise.resolve().then(testSuccessAtelierAfterChoices),
  Promise.resolve().then(testObsoleteFingerprintBlocked),
  Promise.resolve().then(testBusinessErrorStayVerify),
  Promise.resolve().then(testTopologyObjectNotMutated),
  Promise.resolve().then(() => {
    assert(resolveVerifyDrawingSteps(abc).includes("interiors"), "abc interiors step");
  }),
  Promise.resolve().then(() => {
    assert(
      hasAppliedUserTopologyChoices({
        componentMode: "single_tool",
        keptComponentIds: null,
        interiorIntents: {},
        connectionGroup: ["c-outer"],
        sourceFingerprint: "fp-person",
      }),
      "componentMode counts as applied",
    );
  }),
]).then(() => {
  console.info("topology-decision.test.ts OK");
});
