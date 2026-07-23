export type {
  ImportFlowPhase,
  ImportPipelineDefinition,
  ImportPipelineKind,
  ImportUxStep,
  ImportDetectionSnapshot,
} from "./import-step-types";

export {
  detectDrawingBboxFromFile,
  detectDrawingBboxFromImageData,
  analyzeDrawingBboxFromImageData,
  isHighConfidenceDetection,
  AUTO_CROP_CONFIDENCE_THRESHOLD,
  IMPORT_BBOX_CONFIDENCE_THRESHOLD,
  type AutoCropAnalysisResult,
  type AutoCropDetection,
  type DrawingBboxDetection,
  type DrawingBboxPixels,
} from "./detect-drawing-bbox";

export {
  RASTER_PIPELINE,
  cleaningSettingsForRasterImport,
  rasterConfidenceThreshold,
  rasterImportStepAfterAnalysis,
  rasterImportStepAfterCropValidated,
  rasterPipelineSteps,
  shouldStartRasterPipelineImmediately,
} from "./raster-pipeline";

export {
  SVG_PIPELINE,
  SVG_SUPPRESSED_UX,
  isSvgSuppressedStep,
  isSvgSuppressedUxFeature,
  svgImportStepAfterAnalysis,
  svgPipelineSteps,
} from "./svg-pipeline";

export {
  inferSourceTypeFromFileName,
  importStepAfterTopology,
  isImportAnalyzing,
  isRasterImportAwaitingValidation,
  resolveImportFlowPhase,
  resolveImportPipelineDefinition,
  resolveImportPipelineKind,
  resolveImportStepAfterAnalysis,
  resolveImportStepAfterCropValidated,
  routeImportAfterAnalysis,
  shouldOfferDrawingCorrection,
  shouldShowImportCropStep,
  shouldShowImportVerifyStep,
  type ImportRouteResult,
  type WorkshopSourceType,
} from "./resolve-import-pipeline";

export {
  buildUserTopologyChoicesForSubmit,
  choicesFromTopologyDecision,
  confirmBlockReason,
  hasAppliedUserTopologyChoices,
  initialUserTopologyChoices,
  isCropConfirmationRequiredErrorCode,
  isManualCropConfirmed,
  isTopologyPendingErrorCode,
  resolveProposedCropRect,
  resolveVerifyDrawingSteps,
  shouldOpenVerifyDrawing,
  validateUserTopologyChoices,
  type ManualCropRect,
  type TopologyChoicesValidation,
  type TopologyComponentMode,
  type TopologyContourProposal,
  type TopologyDecision,
  type TopologyGeometricRole,
  type TopologyProductIntent,
  type UserTopologyChoices,
  type VerifyDrawingStepId,
} from "./topology-decision";

export {
  buildSoftMetierImportPendingDraft,
  classifyWorkshopImportSoftMetier,
  isWorkshopImportMetierRecoverableErrorCode,
  pickWorkshopImportCliFailureFields,
  resolveWorkshopImportCliFailureHttpStatus,
  softMetierVerifyDraftFlags,
  type SoftMetierCleaningSeed,
  type SoftMetierDraftPatch,
  type SoftMetierImportPendingDraft,
  type WorkshopImportCliFailureFields,
  type WorkshopImportSoftMetierKind,
} from "./workshop-import-metier";

export { ImportCropStep } from "./ImportCropStep";
export { ImportVerifyDrawingStep } from "./ImportVerifyDrawingStep";
export type { ImportVerifyDrawingResult } from "./ImportVerifyDrawingStep";
