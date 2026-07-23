import {
  buildSoftMetierImportPendingDraft,
  classifyWorkshopImportSoftMetier,
  isWorkshopImportMetierRecoverableErrorCode,
  pickWorkshopImportCliFailureFields,
  resolveWorkshopImportCliFailureHttpStatus,
} from "../import/workshop-import-metier";
import { shouldShowImportVerifyStep } from "../import/resolve-import-pipeline";
import type { TopologyDecision, UserTopologyChoices } from "../import/topology-decision";
import { DEFAULT_WORKSHOP_CLEANING } from "./import-workshop-drawing";
import { createDefaultWorkshopDraft } from "./workshop-types";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function cropTopo(over: Partial<TopologyDecision> = {}): TopologyDecision {
  return {
    decision: "confirm_crop",
    confidence: 0.55,
    reasons: ["crop_required"],
    proposals: [],
    proposedComponentMode: null,
    proposedConnection: "none",
    bridgePairIds: null,
    needsUserConfirmation: false,
    needsCrop: true,
    proposedCropRect: { x: 0.1, y: 0.1, width: 0.7, height: 0.7 },
    sourceFingerprint: "fp-crop",
    ...over,
  };
}

function topologyPendingTopo(): TopologyDecision {
  return {
    decision: "confirm_components",
    confidence: 0.4,
    reasons: ["bridge_suggested"],
    proposals: [],
    proposedComponentMode: "single_tool",
    proposedConnection: "bridge_suggested",
    bridgePairIds: ["a", "b"],
    needsUserConfirmation: true,
    needsCrop: false,
    sourceFingerprint: "fp-topo",
  };
}

const cropUserDecisions: UserTopologyChoices = {
  componentMode: null,
  keptComponentIds: null,
  interiorIntents: {},
  connectionGroup: null,
  sourceFingerprint: "fp-crop",
};

// --- Route métier HTTP status ---
assert(
  resolveWorkshopImportCliFailureHttpStatus("topology_pending_user_confirmation", 1) === 422,
  "route: topology_pending → 422",
);
assert(
  resolveWorkshopImportCliFailureHttpStatus("crop_confirmation_required", 1) === 422,
  "route: crop_confirmation_required → 422",
);
assert(
  resolveWorkshopImportCliFailureHttpStatus("analyze_failed", 1) === 500,
  "route: real analyze_failed stays 500",
);
assert(
  resolveWorkshopImportCliFailureHttpStatus("mesh_failed", 2) === 500,
  "route: unrecognized métier / technical non-zero stays 500",
);
assert(
  resolveWorkshopImportCliFailureHttpStatus("analyze_failed", 0) === 422,
  "route: CLI exit 0 with ok:false still 422 (preserved)",
);
assert(
  !isWorkshopImportMetierRecoverableErrorCode("analyze_failed"),
  "recoverable list not widened to analyze_failed",
);
assert(
  !isWorkshopImportMetierRecoverableErrorCode("session_not_found"),
  "recoverable list not widened to session_not_found",
);

// --- Route preserves crop contract fields ---
const cropFields = pickWorkshopImportCliFailureFields({
  topologyDecision: cropTopo() as unknown as Record<string, unknown>,
  userDecisions: cropUserDecisions as unknown as Record<string, unknown>,
  sourceType: "image",
  sourcePreviewUrl: "/api/workshop/session/abc/source.png",
});
assert(cropFields.topologyDecision !== undefined, "preserves topologyDecision");
assert(cropFields.userDecisions !== undefined, "preserves userDecisions");
assert(cropFields.sourceType === "image", "preserves sourceType");
assert(
  cropFields.sourcePreviewUrl === "/api/workshop/session/abc/source.png",
  "preserves sourcePreviewUrl",
);

const nestedFields = pickWorkshopImportCliFailureFields({
  preview: {
    topologyDecision: { needsCrop: true },
    userDecisions: { sourceFingerprint: "nested" },
  },
});
assert(
  (nestedFields.topologyDecision as { needsCrop?: boolean })?.needsCrop === true,
  "falls back to preview.topologyDecision",
);

// --- Soft métier classification counterexamples ---
assert(
  classifyWorkshopImportSoftMetier({
    errorCode: "crop_confirmation_required",
    topologyDecision: cropTopo(),
  }) === "crop_confirmation",
  "valid crop_confirmation_required → soft crop",
);

assert(
  classifyWorkshopImportSoftMetier({
    errorCode: "topology_pending_user_confirmation",
    topologyDecision: topologyPendingTopo(),
  }) === "topology_pending",
  "topology pending contract stays soft",
);

assert(
  classifyWorkshopImportSoftMetier({
    errorCode: "crop_confirmation_required",
    topologyDecision: cropTopo({ needsCrop: false }),
  }) === "hard_error",
  "crop_confirmation_required without needsCrop fails closed",
);

assert(
  classifyWorkshopImportSoftMetier({
    errorCode: "crop_confirmation_required",
    topologyDecision: null,
  }) === "hard_error",
  "crop_confirmation_required without topologyDecision fails closed",
);

assert(
  classifyWorkshopImportSoftMetier({
    errorCode: "analyze_failed",
    topologyDecision: cropTopo(),
  }) === "hard_error",
  "unknown / technical errors stay hard errors",
);

// --- Pure builder consumed by useWorkshopDraft: full soft crop transition ---
const topology = cropTopo();
const cropDraft = buildSoftMetierImportPendingDraft({
  errorCode: "crop_confirmation_required",
  topologyDecision: topology,
  userDecisions: cropUserDecisions,
  sessionId: "sess-crop-1",
  sourceType: "image",
  sourcePreviewUrl: "/api/workshop/session/sess-crop-1/source.png",
  drawingLabel: "motif.png",
  projectName: "motif",
  baseCleaning: DEFAULT_WORKSHOP_CLEANING,
});
assert(cropDraft !== null, "crop_confirmation_required with needsCrop builds soft draft");
assert(cropDraft!.importStatus === "ready", "soft crop: importStatus=ready");
assert(cropDraft!.importStep === "verify", "soft crop: importStep=verify");
assert(cropDraft!.importError === null, "soft crop: importError=null");
assert(cropDraft!.topologyDecision === topology, "soft crop: topologyDecision preserved");
assert(
  cropDraft!.userTopologyChoices?.sourceFingerprint === "fp-crop",
  "soft crop: userDecisions preserved",
);
assert(cropDraft!.importSessionId === "sess-crop-1", "soft crop: sessionId preserved");
assert(cropDraft!.sourceType === "image", "soft crop: sourceType preserved");
assert(
  cropDraft!.sourcePreviewUrl === "/api/workshop/session/sess-crop-1/source.png",
  "soft crop: sourcePreviewUrl preserved",
);
assert(
  cropDraft!.cleaning.manualCrop?.x === 0.1 &&
    cropDraft!.cleaning.manualCrop?.y === 0.1 &&
    cropDraft!.cleaning.manualCrop?.width === 0.7 &&
    cropDraft!.cleaning.manualCrop?.height === 0.7,
  "soft crop: manualCrop initialized from proposedCropRect",
);
assert(cropDraft!.cleaning.autoCrop === false, "soft crop: autoCrop=false");
assert(cropDraft!.cleaning.useManualCrop === false, "soft crop: useManualCrop=false");

const afterCrop = {
  ...createDefaultWorkshopDraft(),
  ...cropDraft!,
};
assert(
  shouldShowImportVerifyStep(afterCrop),
  "soft crop draft is compatible with shouldShowImportVerifyStep",
);

// --- Direct counterexamples on the same builder ---
assert(
  buildSoftMetierImportPendingDraft({
    errorCode: "crop_confirmation_required",
    topologyDecision: null,
    sessionId: "sess-x",
    sourceType: "image",
    sourcePreviewUrl: "/x.png",
    drawingLabel: "x.png",
    projectName: "x",
    baseCleaning: DEFAULT_WORKSHOP_CLEANING,
  }) === null,
  "builder: crop_confirmation_required without topologyDecision → hard error",
);

assert(
  buildSoftMetierImportPendingDraft({
    errorCode: "crop_confirmation_required",
    topologyDecision: cropTopo({ needsCrop: false }),
    sessionId: "sess-x",
    sourceType: "image",
    sourcePreviewUrl: "/x.png",
    drawingLabel: "x.png",
    projectName: "x",
    baseCleaning: DEFAULT_WORKSHOP_CLEANING,
  }) === null,
  "builder: crop_confirmation_required with needsCrop=false → hard error",
);

assert(
  buildSoftMetierImportPendingDraft({
    errorCode: "analyze_failed",
    topologyDecision: cropTopo(),
    sessionId: "sess-x",
    sourceType: "image",
    sourcePreviewUrl: "/x.png",
    drawingLabel: "x.png",
    projectName: "x",
    baseCleaning: DEFAULT_WORKSHOP_CLEANING,
  }) === null,
  "builder: analyze_failed → hard error",
);

const topoDraft = buildSoftMetierImportPendingDraft({
  errorCode: "topology_pending_user_confirmation",
  topologyDecision: topologyPendingTopo(),
  userDecisions: {
    componentMode: "single_tool",
    keptComponentIds: ["a"],
    interiorIntents: {},
    connectionGroup: null,
    sourceFingerprint: "fp-topo",
  },
  sessionId: "sess-topo-1",
  sourceType: "svg",
  sourcePreviewUrl: null,
  drawingLabel: "multi.svg",
  projectName: "multi",
  baseCleaning: DEFAULT_WORKSHOP_CLEANING,
});
assert(topoDraft !== null, "topology_pending_user_confirmation keeps soft path");
assert(topoDraft!.importStep === "verify", "topology pending still opens verify");
assert(
  topoDraft!.userTopologyChoices === null,
  "topology pending clears prior user choices (unchanged behavior)",
);
assert(
  topoDraft!.cleaning.manualCrop === null && topoDraft!.cleaning.autoCrop === true,
  "topology pending keeps default cleaning (no crop seed)",
);
assert(
  shouldShowImportVerifyStep({ ...createDefaultWorkshopDraft(), ...topoDraft! }),
  "topology pending draft remains verify-compatible",
);

console.info("workshop-import-crop-metier.test.ts OK");
