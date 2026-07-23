import {
  isCropConfirmationRequiredErrorCode,
  isTopologyPendingErrorCode,
  resolveProposedCropRect,
  type ManualCropRect,
  type TopologyDecision,
  type UserTopologyChoices,
} from "./topology-decision";

/** HTTP métier recoverable on initial Workshop import — do not widen beyond these two. */
export function isWorkshopImportMetierRecoverableErrorCode(
  errorCode: string | undefined,
): boolean {
  return (
    isTopologyPendingErrorCode(errorCode) ||
    isCropConfirmationRequiredErrorCode(errorCode)
  );
}

/**
 * Status for CLI import failure payloads.
 * Only topology pending + crop confirmation are forced métier 422;
 * other non-zero exits stay technical (500) unless CLI exited 0 with ok:false.
 */
export function resolveWorkshopImportCliFailureHttpStatus(
  errorCode: string | undefined,
  cliExitCode: number,
): 422 | 500 {
  if (isWorkshopImportMetierRecoverableErrorCode(errorCode)) {
    return 422;
  }
  return cliExitCode === 0 ? 422 : 500;
}

export type WorkshopImportSoftMetierKind =
  | "topology_pending"
  | "crop_confirmation"
  | "hard_error";

/**
 * Soft-handle classification for initial import (!ok métier).
 * - topology pending with needsUserConfirmation → verify
 * - crop_confirmation_required with needsCrop → verify
 * - crop_confirmation_required without usable needsCrop → hard_error (fail-closed)
 * - anything else → hard_error
 */
export function classifyWorkshopImportSoftMetier(input: {
  errorCode?: string;
  topologyDecision?: Pick<
    TopologyDecision,
    "needsCrop" | "needsUserConfirmation"
  > | null;
}): WorkshopImportSoftMetierKind {
  if (
    isTopologyPendingErrorCode(input.errorCode) &&
    input.topologyDecision?.needsUserConfirmation
  ) {
    return "topology_pending";
  }
  if (isCropConfirmationRequiredErrorCode(input.errorCode)) {
    if (input.topologyDecision?.needsCrop) {
      return "crop_confirmation";
    }
    return "hard_error";
  }
  return "hard_error";
}

export interface WorkshopImportCliFailureFields {
  topologyDecision?: Record<string, unknown>;
  userDecisions?: Record<string, unknown>;
  sourceType?: string;
  sourcePreviewUrl?: string;
}

/** Preserve crop/topology session fields needed by FE3 when import CLI fails métier. */
export function pickWorkshopImportCliFailureFields(payload: {
  topologyDecision?: Record<string, unknown>;
  userDecisions?: Record<string, unknown>;
  preview?: Record<string, unknown>;
  sourceType?: string;
  sourcePreviewUrl?: string;
}): WorkshopImportCliFailureFields {
  const topologyDecision =
    payload.topologyDecision ??
    (payload.preview?.topologyDecision as Record<string, unknown> | undefined);
  const userDecisions =
    payload.userDecisions ??
    (payload.preview?.userDecisions as Record<string, unknown> | undefined);
  return {
    ...(topologyDecision ? { topologyDecision } : {}),
    ...(userDecisions ? { userDecisions } : {}),
    ...(payload.sourceType ? { sourceType: payload.sourceType } : {}),
    ...(payload.sourcePreviewUrl
      ? { sourcePreviewUrl: payload.sourcePreviewUrl }
      : {}),
  };
}

export type SoftMetierDraftPatch = {
  importStatus: "ready";
  importError: null;
  analysisReady: true;
  importStep: "verify";
  pipelineStatus: "ready";
  pipelineError: null;
  previewStale: false;
  topologyDecision: TopologyDecision;
  userTopologyChoices: UserTopologyChoices | null;
};

/** Shared draft flags when soft-opening FE3 verify from import métier response. */
export function softMetierVerifyDraftFlags(input: {
  topology: TopologyDecision;
  userDecisions?: UserTopologyChoices | null;
  clearUserChoices?: boolean;
}): SoftMetierDraftPatch {
  return {
    importStatus: "ready",
    importError: null,
    analysisReady: true,
    importStep: "verify",
    pipelineStatus: "ready",
    pipelineError: null,
    previewStale: false,
    topologyDecision: input.topology,
    userTopologyChoices: input.clearUserChoices
      ? null
      : (input.userDecisions ?? null),
  };
}

/** Cleaning seed passed by the draft hook (DEFAULT_WORKSHOP_CLEANING). */
export type SoftMetierCleaningSeed = {
  denoise: number;
  smooth: number;
  invert: boolean;
  autoCrop: boolean;
  useManualCrop: boolean;
  manualCrop: ManualCropRect | null;
  contourFidelity: "inside" | "center" | "outside";
};

export type SoftMetierImportPendingDraft = SoftMetierDraftPatch & {
  importSessionId: string | null;
  preview: null;
  lastValidPreview: null;
  detectedContourUrl: null;
  sourcePreviewUrl: string | null;
  sourceType: "image" | "svg" | null;
  drawingLabel: string;
  projectName: string;
  hasDrawing: true;
  cleaning: SoftMetierCleaningSeed;
  lastAppliedCleaning: null;
  importDetection: null;
  rasterCrop: null;
  cropAdjustOpen: false;
  correctionOpen: false;
  previewRevision: 0;
  contourRevision: 0;
};

/**
 * Pure builder for the soft métier import → FE3 verify draft transition.
 * Returns null when classification is hard_error (fail-closed).
 * Consumed by useWorkshopDraft on initial import !ok.
 */
export function buildSoftMetierImportPendingDraft(input: {
  errorCode?: string;
  topologyDecision?: TopologyDecision | null;
  userDecisions?: UserTopologyChoices | null;
  sessionId?: string | null;
  prevImportSessionId?: string | null;
  sourceType: "image" | "svg" | null;
  sourcePreviewUrl?: string | null;
  drawingLabel: string;
  projectName: string;
  baseCleaning: SoftMetierCleaningSeed;
}): SoftMetierImportPendingDraft | null {
  const softKind = classifyWorkshopImportSoftMetier({
    errorCode: input.errorCode,
    topologyDecision: input.topologyDecision,
  });
  if (softKind === "hard_error") {
    return null;
  }
  const topology = input.topologyDecision!;
  const proposedCrop =
    softKind === "crop_confirmation"
      ? resolveProposedCropRect(topology, null)
      : null;
  const cleaning: SoftMetierCleaningSeed =
    softKind === "crop_confirmation" && proposedCrop
      ? {
          ...input.baseCleaning,
          manualCrop: proposedCrop,
          useManualCrop: false,
          autoCrop: false,
        }
      : { ...input.baseCleaning };
  return {
    ...softMetierVerifyDraftFlags({
      topology,
      userDecisions: input.userDecisions ?? null,
      clearUserChoices: softKind === "topology_pending",
    }),
    importSessionId: input.sessionId ?? input.prevImportSessionId ?? null,
    preview: null,
    lastValidPreview: null,
    detectedContourUrl: null,
    sourcePreviewUrl: input.sourcePreviewUrl ?? null,
    sourceType: input.sourceType,
    drawingLabel: input.drawingLabel,
    projectName: input.projectName,
    hasDrawing: true,
    cleaning,
    lastAppliedCleaning: null,
    importDetection: null,
    rasterCrop: null,
    cropAdjustOpen: false,
    correctionOpen: false,
    previewRevision: 0,
    contourRevision: 0,
  };
}
