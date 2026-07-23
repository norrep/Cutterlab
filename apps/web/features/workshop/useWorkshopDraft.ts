"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  clampMaxDimensionMmForTool,
  clampSizeCmForTool,
  createDefaultWorkshopDraft,
  hydrateMaterialIntent,
  WORKSHOP_STORAGE_KEY,
  workshopSizeBoundsForTool,
  type MaterialIntentId,
  type WorkshopDraft,
} from "@/features/workshop/workshop-types";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import type { ToolChoiceId } from "@/features/home/mock-data";
import {
  DEFAULT_WORKSHOP_CLEANING,
  importWorkshopDrawing,
  generateWorkshopPreview,
  reprocessWorkshopContour,
  type WorkshopCleaningSettings,
} from "@/features/workshop/import-workshop-drawing";
import {
  cleaningSettingsForRasterImport,
  detectDrawingBboxFromFile,
  hasAppliedUserTopologyChoices,
  importStepAfterTopology,
  inferSourceTypeFromFileName,
  isCropConfirmationRequiredErrorCode,
  isManualCropConfirmed,
  isRasterImportAwaitingValidation,
  isTopologyPendingErrorCode,
  resolveImportStepAfterCropValidated,
  resolveProposedCropRect,
  routeImportAfterAnalysis,
  shouldOfferDrawingCorrection,
} from "@/features/import";
import type { UserTopologyChoices } from "@/features/import/topology-decision";
import { cleanupLog } from "@/features/workshop/workshop-cleanup-debug";
import { resolveWorkshopImportUserMessage } from "@/features/workshop/workshop-import-errors";
import {
  CLEANUP_DEBOUNCE_MS,
  CLEANUP_INTERRUPTED_MESSAGE,
  CONTOUR_WATCHDOG_MS,
  GENERATE_DEBOUNCE_MS,
  isCleanupBusyStatus,
  isContourBusyStatus,
  isGenerateBusyStatus,
  isWaitingForPreviewStatus,
} from "@/features/workshop/workshop-cleanup-pipeline";
import { hydratePreviewStale } from "@/features/workshop/preview-activity";
import {
  isContourIntentStale,
  shouldRunDebouncedContour,
} from "@/features/workshop/workshop-pipeline-intent";
import { withPreviewCacheBust } from "@/features/workshop/workshop-preview-fixture";
import {
  alignPreviewWorkshopSize,
  isDisplayableWorkshopPreview,
  resolveWorkshopDisplayPreview,
  shouldRecoverWorkshopPipeline,
} from "@/features/workshop/workshop-preview-display";
import {
  confirmRasterCrop,
  createRasterCropState,
  readRasterSourceDimensions,
} from "@/features/workshop/raster-crop-state";
import { resolveWorkshopSourcePreviewUrl } from "@/features/workshop/workshop-session-urls";
import { logSmartImportFlow } from "@/features/workshop/smart-import-flow-log";

function normalizeCleaning(raw: Partial<WorkshopCleaningSettings> | undefined): WorkshopCleaningSettings {
  const fidelity = raw?.contourFidelity;
  const contourFidelity =
    fidelity === "inside" || fidelity === "center" || fidelity === "outside"
      ? fidelity
      : "center";
  return {
    ...DEFAULT_WORKSHOP_CLEANING,
    ...raw,
    manualCrop: raw?.manualCrop ?? null,
    contourFidelity,
  };
}

function mergePreviewContour(
  base: PreviewAssetView | null,
  incoming: PreviewAssetView,
): PreviewAssetView {
  if (!base) return incoming;
  return {
    ...base,
    detectedContour: incoming.detectedContour ?? base.detectedContour,
  };
}

/** @deprecated Contour seul — ne plus promouvoir en preview affichable. */

function aspectRatioFromPreview(preview: PreviewAssetView | null | undefined): number | undefined {
  const ratio = preview?.workshopSize?.aspectRatio;
  return ratio && ratio > 0 ? ratio : undefined;
}

function readStoredDraft(): WorkshopDraft | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(WORKSHOP_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<WorkshopDraft> & { useCase?: string };
    const base = { ...createDefaultWorkshopDraft(), ...parsed };
    const toolType = base.toolType ?? "cutter";
    return {
      ...base,
      toolType,
      sizeCm: clampSizeCmForTool(base.sizeCm ?? workshopSizeBoundsForTool(toolType).defaultCm, toolType),
      materialIntent: hydrateMaterialIntent(parsed),
      contourRevision: parsed.contourRevision ?? 0,
      cleaning: normalizeCleaning(parsed.cleaning),
      lastAppliedCleaning: parsed.lastAppliedCleaning
        ? normalizeCleaning(parsed.lastAppliedCleaning)
        : null,
      pipelineStatus: isCleanupBusyStatus(parsed.pipelineStatus ?? "idle")
        ? "error"
        : (parsed.pipelineStatus ?? "idle"),
      pipelineError: isCleanupBusyStatus(parsed.pipelineStatus ?? "idle")
        ? CLEANUP_INTERRUPTED_MESSAGE
        : (parsed.pipelineError ?? null),
      previewStale: hydratePreviewStale(parsed.pipelineStatus ?? "idle"),
      importStep: parsed.importStep ?? "atelier",
      topologyDecision: parsed.topologyDecision ?? null,
      userTopologyChoices: parsed.userTopologyChoices ?? null,
      importDetection: parsed.importDetection
        ? {
            confidence: parsed.importDetection.confidence,
            reason: parsed.importDetection.reason ?? "",
            reasons:
              parsed.importDetection.reasons ??
              (parsed.importDetection.reason ? [parsed.importDetection.reason] : []),
            componentCount: parsed.importDetection.componentCount ?? 0,
          }
        : null,
      rasterCrop: parsed.rasterCrop ?? null,
      cropAdjustOpen: false,
      previewRevision:
        parsed.lastValidPreview?.modelUrl || parsed.preview?.modelUrl
          ? Math.max(1, parsed.previewRevision ?? 0)
          : (parsed.previewRevision ?? 0),
    };
  } catch {
    return null;
  }
}

function persistDraft(draft: WorkshopDraft) {
  window.localStorage.setItem(WORKSHOP_STORAGE_KEY, JSON.stringify(draft));
}

export interface CleaningSettingsChangeOptions {
  /** Lance le pipeline serveur (sliders, réactivation auto-crop). */
  apply?: boolean;
}

export function useWorkshopDraft() {
  const [draft, setDraft] = useState<WorkshopDraft>(createDefaultWorkshopDraft);
  const [hydrated, setHydrated] = useState(false);
  const [watchdogEpoch, setWatchdogEpoch] = useState(0);

  const contourDebounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const generateDebounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const contourAbortRef = useRef<AbortController | null>(null);
  const generateAbortRef = useRef<AbortController | null>(null);
  const pendingCleaningRef = useRef<WorkshopCleaningSettings | null>(null);
  const contourIntentRevisionRef = useRef(0);
  const generateIntentRevisionRef = useRef(0);
  const pipelineStartedAtRef = useRef(0);
  const draftRef = useRef(draft);
  const recoveredPipelineSessionRef = useRef<string | null>(null);
  draftRef.current = draft;

  useEffect(() => {
    const stored = readStoredDraft();
    if (stored) setDraft(stored);
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    persistDraft(draft);
  }, [draft, hydrated]);

  const updateDraftState = useCallback((updater: (prev: WorkshopDraft) => WorkshopDraft) => {
    setDraft((prev) => {
      const next = updater(prev);
      draftRef.current = next;
      if (hydrated) persistDraft(next);
      return next;
    });
  }, [hydrated]);

  const clearContourDebounce = useCallback(() => {
    if (contourDebounceRef.current) {
      clearTimeout(contourDebounceRef.current);
      contourDebounceRef.current = null;
    }
  }, []);

  const clearGenerateDebounce = useCallback(() => {
    if (generateDebounceRef.current) {
      clearTimeout(generateDebounceRef.current);
      generateDebounceRef.current = null;
    }
  }, []);

  const abortContourJob = useCallback(() => {
    contourAbortRef.current?.abort();
  }, []);

  const abortGenerateJob = useCallback(() => {
    generateAbortRef.current?.abort();
  }, []);

  const abortAllPipelineJobs = useCallback(() => {
    abortContourJob();
    abortGenerateJob();
  }, [abortContourJob, abortGenerateJob]);

  const getJobContext = useCallback((cleaning: WorkshopCleaningSettings) => {
    const prev = draftRef.current;
    const bounds = workshopSizeBoundsForTool(prev.toolType);
    const sizeCm = clampSizeCmForTool(prev.sizeCm || bounds.defaultCm, prev.toolType);
    const widthMm = clampMaxDimensionMmForTool(Math.round(sizeCm * 10), prev.toolType);
    return {
      sessionId: prev.importSessionId,
      /** Plus grande dimension cible (mm) — ancien nom widthMm conservé pour l'API. */
      widthMm,
      productType: prev.toolType,
      materialIntent: prev.materialIntent,
      cleaning,
      fallbackPreview: prev.lastValidPreview ?? prev.preview,
      fallbackCleaning: prev.lastAppliedCleaning ?? prev.cleaning,
    };
  }, []);

  const hasPendingContourWork = useCallback(() => {
    return Boolean(
      contourDebounceRef.current ||
        contourAbortRef.current ||
        generateDebounceRef.current ||
        generateAbortRef.current,
    );
  }, []);

  const runContourPhase = useCallback(
    async (
      cleaning: WorkshopCleaningSettings,
      options?: {
        intentRev?: number;
        userTopologyChoices?: UserTopologyChoices | null;
      },
    ): Promise<boolean> => {
      abortContourJob();
      clearContourDebounce();

      const intentRev =
        options?.intentRev ?? ++contourIntentRevisionRef.current;

      const abortController = new AbortController();
      contourAbortRef.current = abortController;

      const ctx = getJobContext(cleaning);
      if (!ctx.sessionId) {
        updateDraftState((prev) => ({
          ...prev,
          pipelineStatus: "error",
          pipelineError: "Session expirée — réimportez votre dessin.",
          previewStale: false,
        }));
        return false;
      }

      pipelineStartedAtRef.current = Date.now();
      setWatchdogEpoch((epoch) => epoch + 1);

      cleanupLog("contour start", intentRev);
      logSmartImportFlow("processing", {
        sourceFileType: draftRef.current.sourceType,
        requestId: intentRev,
        generationStarted: true,
        sessionId: ctx.sessionId,
      });
      updateDraftState((prev) => ({
        ...prev,
        pipelineStatus: "cleaning",
        pipelineError: null,
        cleaning,
      }));

      const isStaleIntent = () =>
        isContourIntentStale(intentRev, contourIntentRevisionRef.current);

      const releaseCleaning = () => {
        if (intentRev !== contourIntentRevisionRef.current) return;
        if (hasPendingContourWork()) return;
        updateDraftState((prev) =>
          prev.pipelineStatus === "cleaning"
            ? { ...prev, pipelineStatus: "ready", pipelineError: null }
            : prev,
        );
      };

      try {
        const result = await reprocessWorkshopContour(
          {
            sessionId: ctx.sessionId,
            widthMm: ctx.widthMm,
            productType: ctx.productType,
            cleaning,
            revision: intentRev,
            userTopologyChoices: options?.userTopologyChoices ?? null,
          },
          abortController.signal,
        );

        if (isStaleIntent()) {
          cleanupLog("contour ignored (stale intent)", intentRev);
          return false;
        }

        if (
          result.errorCode === "aborted" ||
          result.errorCode === "superseded"
        ) {
          cleanupLog(`contour skipped (${result.errorCode})`, intentRev);
          if (intentRev === contourIntentRevisionRef.current) {
            releaseCleaning();
          }
          return false;
        }

        if (!result.ok || !result.preview) {
          cleanupLog("contour failed", intentRev);
          logSmartImportFlow("failed", {
            sourceFileType: draftRef.current.sourceType,
            requestId: intentRev,
            error: result.error,
            errorCode: result.errorCode,
          });
          const topology =
            result.topologyDecision ??
            result.preview?.topologyDecision ??
            draftRef.current.topologyDecision;
          const cropRequired =
            isCropConfirmationRequiredErrorCode(result.errorCode) ||
            Boolean(topology?.needsCrop && !isManualCropConfirmed(cleaning));
          const userMessage =
            result.error ??
            "Impossible de mettre à jour le contour avec ces réglages.";
          updateDraftState((prev) => {
            const onVerify = prev.importStep === "verify";
            const obsolete = result.errorCode === "topology_choices_obsolete";
            const pendingAgain =
              isTopologyPendingErrorCode(result.errorCode) &&
              topology?.needsUserConfirmation;
            const proposedCrop = resolveProposedCropRect(
              topology,
              prev.cleaning.manualCrop,
            );
            const nextCleaning =
              cropRequired && proposedCrop
                ? {
                    ...cleaning,
                    manualCrop: proposedCrop,
                    useManualCrop: false,
                    autoCrop: false,
                  }
                : cleaning;
            let nextStep: WorkshopDraft["importStep"] =
              obsolete || pendingAgain
                ? "verify"
                : onVerify
                  ? "verify"
                  : prev.importStep;
            if (cropRequired) {
              nextStep =
                topology?.needsUserConfirmation && !hasAppliedUserTopologyChoices(prev.userTopologyChoices)
                  ? "verify"
                  : "crop";
            }
            return {
              ...prev,
              pipelineStatus: "ready",
              pipelineError: onVerify || cropRequired ? null : userMessage,
              importError:
                onVerify || obsolete || pendingAgain || cropRequired
                  ? null
                  : prev.importError,
              preview: ctx.fallbackPreview ?? prev.preview,
              lastValidPreview: ctx.fallbackPreview ?? prev.lastValidPreview,
              cleaning: cropRequired ? nextCleaning : (ctx.fallbackCleaning ?? cleaning),
              previewStale: false,
              importStep: nextStep,
              topologyDecision: topology ?? prev.topologyDecision,
              userTopologyChoices:
                obsolete || pendingAgain || cropRequired ? null : prev.userTopologyChoices,
            };
          });
          return false;
        }

        cleanupLog("contour ready", intentRev);
        logSmartImportFlow("contour_completed", {
          sourceFileType: draftRef.current.sourceType,
          requestId: intentRev,
          generationCompleted: true,
        });
        updateDraftState((prev) => {
          const nextContourRevision = prev.contourRevision + 1;
          const hadDisplayable = isDisplayableWorkshopPreview(
            prev.lastValidPreview,
            prev.previewRevision,
          );
          const topology =
            result.topologyDecision ??
            result.preview?.topologyDecision ??
            prev.topologyDecision;
          const appliedChoices =
            options?.userTopologyChoices ?? prev.userTopologyChoices;
          const nextStep =
            prev.importStep === "crop" && !topology?.needsCrop
              ? resolveImportStepAfterCropValidated()
              : importStepAfterTopology({
                  currentStep: prev.importStep === "verify" ? "verify" : "atelier",
                  topology,
                  hasUserChoices: hasAppliedUserTopologyChoices(appliedChoices),
                  cleaning,
                });
          cleanupLog(`draft updated rev=${intentRev} contourRevision=${nextContourRevision}`);
          return {
            ...prev,
            pipelineStatus: nextStep === "verify" ? "ready" : "waitingForPreview",
            pipelineError: null,
            importError: null,
            contourRevision: nextContourRevision,
            detectedContourUrl: result.preview?.detectedContour?.svgUrl ?? prev.detectedContourUrl,
            sourcePreviewUrl: result.sourcePreviewUrl ?? prev.sourcePreviewUrl,
            cleaning,
            previewStale: hadDisplayable,
            topologyDecision: topology,
            userTopologyChoices: appliedChoices,
            importStep: nextStep,
          };
        });
        return true;
      } catch (error) {
        if (isStaleIntent()) {
          return false;
        }
        if (error instanceof Error && error.message === "SUPERSEDED") {
          cleanupLog("contour superseded (worker)", intentRev);
          if (intentRev === contourIntentRevisionRef.current) {
            releaseCleaning();
          }
          return false;
        }
        updateDraftState((prev) => ({
          ...prev,
          pipelineStatus: "ready",
          pipelineError:
            error instanceof Error
              ? error.message
              : "Erreur inattendue lors de la mise à jour.",
          preview: ctx.fallbackPreview ?? prev.preview,
          lastValidPreview: ctx.fallbackPreview ?? prev.lastValidPreview,
          cleaning: ctx.fallbackCleaning ?? cleaning,
          previewStale: false,
        }));
        return false;
      } finally {
        if (
          intentRev === contourIntentRevisionRef.current &&
          contourAbortRef.current === abortController
        ) {
          contourAbortRef.current = null;
        }
      }
    },
    [
      abortContourJob,
      clearContourDebounce,
      getJobContext,
      hasPendingContourWork,
      updateDraftState,
    ],
  );

  const runGeneratePhase = useCallback(
    async (cleaning: WorkshopCleaningSettings): Promise<boolean> => {
      abortGenerateJob();

      const generateRev = ++generateIntentRevisionRef.current;
      const contourRevAtSchedule = contourIntentRevisionRef.current;

      const abortController = new AbortController();
      generateAbortRef.current = abortController;

      const ctx = getJobContext(cleaning);
      if (!ctx.sessionId) {
        return false;
      }

      if (contourRevAtSchedule !== contourIntentRevisionRef.current) {
        cleanupLog("generate cancelled (contour moved)", generateRev);
        return false;
      }

      cleanupLog("generate start", generateRev);
      logSmartImportFlow("generating_preview", {
        sourceFileType: draftRef.current.sourceType,
        requestId: generateRev,
        generationStarted: true,
        physicalSizeMm: ctx.widthMm,
      });
      updateDraftState((prev) => ({
        ...prev,
        pipelineStatus: "generatingPreview",
        pipelineError: null,
        cleaning,
      }));

      try {
        const result = await generateWorkshopPreview(
          {
            sessionId: ctx.sessionId,
            widthMm: ctx.widthMm,
            productType: ctx.productType,
            materialIntent: ctx.materialIntent,
            cleaning,
          },
          abortController.signal,
        );

        if (generateRev !== generateIntentRevisionRef.current) {
          cleanupLog("generate superseded", generateRev);
          if (!hasPendingContourWork()) {
            updateDraftState((prev) =>
              prev.pipelineStatus === "generatingPreview"
                ? { ...prev, pipelineStatus: "ready" }
                : prev,
            );
          }
          return false;
        }

        if (result.errorCode === "aborted") {
          cleanupLog("generate cancelled", generateRev);
          if (
            generateRev === generateIntentRevisionRef.current &&
            !hasPendingContourWork()
          ) {
            updateDraftState((prev) =>
              prev.pipelineStatus === "generatingPreview"
                ? {
                    ...prev,
                    pipelineStatus: "ready",
                    pipelineError: null,
                    previewStale: false,
                  }
                : prev,
            );
          }
          return false;
        }

        if (!result.ok || !result.preview) {
          cleanupLog("generate failed", generateRev);
          updateDraftState((prev) => ({
            ...prev,
            pipelineStatus: "ready",
            pipelineError:
              result.errorCode === "timeout"
                ? null
                : (result.error ??
                  "Affinage 3D indisponible — le contour reste affiché."),
            preview: ctx.fallbackPreview ?? prev.preview,
            lastValidPreview: ctx.fallbackPreview ?? prev.lastValidPreview,
            cleaning: ctx.fallbackCleaning ?? cleaning,
            previewStale: false,
          }));
          return false;
        }

        cleanupLog("generate ready", generateRev);
        logSmartImportFlow("ready", {
          sourceFileType: draftRef.current.sourceType,
          requestId: generateRev,
          generationCompleted: true,
          modelUrl: result.preview?.modelUrl,
        });
        updateDraftState((prev) => {
          const aligned = alignPreviewWorkshopSize(result.preview!, ctx.widthMm);
          return {
            ...prev,
            pipelineStatus: "ready",
            pipelineError: null,
            importStatus: "ready",
            importError: null,
            analysisReady: true,
            preview: aligned,
            lastValidPreview: aligned,
            aspectRatio: aspectRatioFromPreview(aligned) ?? prev.aspectRatio,
            previewRevision: prev.previewRevision + 1,
            detectedContourUrl: aligned.detectedContour?.svgUrl ?? prev.detectedContourUrl,
            sourcePreviewUrl: result.sourcePreviewUrl ?? prev.sourcePreviewUrl,
            cleaning,
            lastAppliedCleaning: cleaning,
            previewStale: true,
          };
        });
        return true;
      } catch (error) {
        if (generateRev !== generateIntentRevisionRef.current) return false;
        cleanupLog("generate failed (exception)", generateRev);
        updateDraftState((prev) => ({
          ...prev,
          pipelineStatus: "ready",
          pipelineError:
            error instanceof Error ? error.message : "Erreur inattendue lors de l'affinage 3D.",
          preview: ctx.fallbackPreview ?? prev.preview,
          lastValidPreview: ctx.fallbackPreview ?? prev.lastValidPreview,
          cleaning: ctx.fallbackCleaning ?? cleaning,
          previewStale: false,
        }));
        return false;
      } finally {
        if (
          generateRev === generateIntentRevisionRef.current &&
          generateAbortRef.current === abortController
        ) {
          generateAbortRef.current = null;
        }
      }
    },
    [abortGenerateJob, getJobContext, hasPendingContourWork, updateDraftState],
  );

  const scheduleGeneratePhase = useCallback(
    (cleaning: WorkshopCleaningSettings) => {
      clearGenerateDebounce();
      cleanupLog("generate scheduled");
      const contourRev = contourIntentRevisionRef.current;
      generateDebounceRef.current = setTimeout(() => {
        generateDebounceRef.current = null;
        if (contourRev !== contourIntentRevisionRef.current) {
          cleanupLog("generate cancelled (contour changed during debounce)");
          return;
        }
        const pending = pendingCleaningRef.current ?? cleaning;
        cleanupLog("generate debounce fired");
        void runGeneratePhase(pending);
      }, GENERATE_DEBOUNCE_MS);
    },
    [clearGenerateDebounce, runGeneratePhase],
  );

  const runCleanupPipeline = useCallback(
    async (
      cleaning: WorkshopCleaningSettings,
      options?: {
        skipContourDebounce?: boolean;
        userTopologyChoices?: UserTopologyChoices | null;
      },
    ): Promise<boolean> => {
      abortContourJob();
      abortGenerateJob();
      clearContourDebounce();
      clearGenerateDebounce();

      const intentRev = ++contourIntentRevisionRef.current;
      pendingCleaningRef.current = cleaning;

      cleanupLog("pipeline scheduled", intentRev);

      updateDraftState((prev) => ({
        ...prev,
        pipelineStatus: "cleaning",
        pipelineError: null,
        cleaning,
        previewStale:
          prev.previewStale ||
          isDisplayableWorkshopPreview(prev.lastValidPreview, prev.previewRevision),
      }));

      const execute = async (): Promise<boolean> => {
        if (
          !shouldRunDebouncedContour(
            intentRev,
            contourIntentRevisionRef.current,
          )
        ) {
          cleanupLog("contour debounce skipped (superseded)", intentRev);
          return false;
        }
        const latest = pendingCleaningRef.current ?? cleaning;
        const ok = await runContourPhase(latest, {
          intentRev,
          userTopologyChoices: options?.userTopologyChoices ?? null,
        });
        if (ok && intentRev === contourIntentRevisionRef.current) {
          cleanupLog("schedule generate", intentRev);
          if (options?.skipContourDebounce) {
            void runGeneratePhase(latest);
          } else {
            scheduleGeneratePhase(latest);
          }
        }
        return ok;
      };

      if (options?.skipContourDebounce) {
        return execute();
      }

      cleanupLog("contour debounce start", intentRev);
      return new Promise<boolean>((resolve) => {
        contourDebounceRef.current = setTimeout(() => {
          contourDebounceRef.current = null;
          void execute().then(resolve);
        }, CLEANUP_DEBOUNCE_MS);
      });
    },
    [
      abortContourJob,
      abortGenerateJob,
      clearContourDebounce,
      clearGenerateDebounce,
      runContourPhase,
      runGeneratePhase,
      scheduleGeneratePhase,
      updateDraftState,
    ],
  );

  const scheduleCleanupApply = useCallback(
    (cleaning: WorkshopCleaningSettings) => {
      cleanupLog("settings changed", contourIntentRevisionRef.current + 1);

      let canApply = false;
      updateDraftState((prev) => {
        canApply = Boolean(prev.importSessionId) && prev.importStatus === "ready";
        if (!canApply) {
          return {
            ...prev,
            cleaning,
            pipelineError: prev.importSessionId
              ? prev.pipelineError
              : "Session expirée — réimportez votre dessin.",
          };
        }
        return {
          ...prev,
          cleaning,
          pipelineError: null,
        };
      });

      if (!canApply) return;

      void runCleanupPipeline(cleaning);
    },
    [runCleanupPipeline, updateDraftState],
  );

  /** Reprend le pipeline interrompu (navigation accueil → atelier avant fin contour/GLB). */
  useEffect(() => {
    if (!hydrated) return;
    if (typeof window === "undefined" || !window.location.pathname.startsWith("/workshop")) {
      return;
    }

    const current = draftRef.current;
    const sessionId = current.importSessionId;
    if (!sessionId || recoveredPipelineSessionRef.current === sessionId) return;
    if (!shouldRecoverWorkshopPipeline(current)) return;

    recoveredPipelineSessionRef.current = sessionId;
    cleanupLog("recover pipeline on hydrate", sessionId.slice(0, 8));
    updateDraftState((prev) => ({
      ...prev,
      pipelineStatus: prev.pipelineStatus === "error" ? "idle" : prev.pipelineStatus,
      pipelineError: null,
    }));
    void runCleanupPipeline(current.cleaning, { skipContourDebounce: true });
  }, [
    hydrated,
    draft.importSessionId,
    draft.importStatus,
    draft.importStep,
    draft.pipelineStatus,
    draft.previewRevision,
    draft.hasDrawing,
    draft.analysisReady,
    draft.lastValidPreview,
    draft.preview,
    draft.lastAppliedCleaning,
    draft.sourceType,
    runCleanupPipeline,
    updateDraftState,
  ]);

  /** Récupère un état `cleaning` orphelin (debounce annulé sans job). */
  useEffect(() => {
    if (draft.pipelineStatus !== "cleaning") return;
    if (contourDebounceRef.current || contourAbortRef.current) return;

    const pending = pendingCleaningRef.current ?? draftRef.current.cleaning;
    if (pending && draftRef.current.importSessionId) {
      cleanupLog("recover orphaned contour debounce");
      void runCleanupPipeline(pending, { skipContourDebounce: true });
      return;
    }

    cleanupLog("state -> ready (orphan cleaning)");
    updateDraftState((prev) =>
      prev.pipelineStatus === "cleaning"
        ? { ...prev, pipelineStatus: "ready", pipelineError: null }
        : prev,
    );
  }, [draft.pipelineStatus, runCleanupPipeline, updateDraftState]);

  /** Watchdog N1 — uniquement pendant une requête contour active. */
  useEffect(() => {
    if (draft.pipelineStatus !== "cleaning") return;
    if (!contourAbortRef.current) return;

    const startedAt = pipelineStartedAtRef.current;
    const remaining = Math.max(0, CONTOUR_WATCHDOG_MS - (Date.now() - startedAt));

    const timer = window.setTimeout(() => {
      if (!contourAbortRef.current) return;
      cleanupLog("contour watchdog timeout");
      contourIntentRevisionRef.current += 1;
      abortContourJob();
      clearContourDebounce();
      updateDraftState((prev) => {
        if (prev.pipelineStatus !== "cleaning") return prev;
        cleanupLog("state -> ready (contour watchdog)");
        return {
          ...prev,
          pipelineStatus: "ready",
          pipelineError: "La mise à jour a pris trop de temps — réessayez.",
          preview: prev.lastValidPreview ?? prev.preview,
          previewStale: false,
        };
      });
    }, remaining);

    return () => window.clearTimeout(timer);
  }, [
    abortContourJob,
    clearContourDebounce,
    draft.pipelineStatus,
    updateDraftState,
    watchdogEpoch,
  ]);

  useEffect(
    () => () => {
      clearContourDebounce();
      clearGenerateDebounce();
      abortAllPipelineJobs();
    },
    [abortAllPipelineJobs, clearContourDebounce, clearGenerateDebounce],
  );

  const selectTool = useCallback((toolType: ToolChoiceId) => {
    updateDraftState((prev) => ({
      ...prev,
      toolType,
      sizeCm: clampSizeCmForTool(prev.sizeCm, toolType),
    }));
  }, [updateDraftState]);

  const selectMaterialIntent = useCallback(
    (materialIntent: MaterialIntentId) => {
      if (process.env.NODE_ENV === "development") {
        console.info(`[material] selected ${materialIntent}`);
      }

      let shouldRegenerate = false;
      let cleaning = draftRef.current.cleaning;

      updateDraftState((prev) => {
        if (prev.materialIntent === materialIntent) return prev;
        shouldRegenerate = Boolean(
          prev.importSessionId &&
            prev.importStatus === "ready" &&
            (prev.preview || prev.lastValidPreview),
        );
        cleaning = prev.cleaning;
        return {
          ...prev,
          materialIntent,
          previewStale: shouldRegenerate ? true : prev.previewStale,
          previewRevision: shouldRegenerate ? prev.previewRevision + 1 : prev.previewRevision,
        };
      });

      if (shouldRegenerate) {
        void runGeneratePhase(cleaning);
      }
    },
    [runGeneratePhase, updateDraftState],
  );

  const selectSizeCm = useCallback(
    (sizeCm: number) => {
      const toolType = draftRef.current.toolType;
      const clamped = clampSizeCmForTool(sizeCm, toolType);
      let shouldRegenerate = false;
      let cleaning = draftRef.current.cleaning;

      updateDraftState((prev) => {
        if (prev.sizeCm === clamped) return prev;
        shouldRegenerate = Boolean(
          prev.importSessionId &&
            prev.importStatus === "ready" &&
            (prev.preview || prev.lastValidPreview),
        );
        cleaning = prev.cleaning;
        return {
          ...prev,
          sizeCm: clamped,
          previewStale: shouldRegenerate ? true : prev.previewStale,
          previewRevision: shouldRegenerate ? prev.previewRevision + 1 : prev.previewRevision,
        };
      });

      if (shouldRegenerate) {
        void runGeneratePhase(cleaning);
      }
    },
    [runGeneratePhase, updateDraftState],
  );

  const updateDraft = useCallback((patch: Partial<WorkshopDraft>) => {
    updateDraftState((prev) => ({ ...prev, ...patch }));
  }, [updateDraftState]);

  const acknowledgePreviewRefined = useCallback(
    (revision: number) => {
      updateDraftState((prev) => {
        if (!prev.previewStale) return prev;
        if (revision !== prev.previewRevision) {
          cleanupLog(
            `preview settle ignored (revision ${revision} != ${prev.previewRevision})`,
          );
          return prev;
        }
        cleanupLog(`preview settled rev=${revision}`);
        return { ...prev, previewStale: false };
      });
    },
    [updateDraftState],
  );

  const setCorrectionOpen = useCallback(
    (correctionOpen: boolean) => {
      updateDraftState((prev) => {
        if (
          correctionOpen &&
          !shouldOfferDrawingCorrection(prev.sourceType, prev.importStep)
        ) {
          return prev;
        }
        return { ...prev, correctionOpen };
      });
    },
    [updateDraftState],
  );

  const setManualCropOpen = useCallback((_manualCropOpen: boolean) => {
    /* legacy no-op */
  }, []);

  const updateCleaningSettings = useCallback(
    (cleaning: WorkshopCleaningSettings, options?: CleaningSettingsChangeOptions) => {
      if (options?.apply) {
        scheduleCleanupApply(cleaning);
        return;
      }
      updateDraftState((prev) => ({ ...prev, cleaning }));
    },
    [scheduleCleanupApply, updateDraftState],
  );

  const retryCleaning = useCallback(() => {
    void runCleanupPipeline(draft.cleaning, { skipContourDebounce: true });
  }, [draft.cleaning, runCleanupPipeline]);

  const revertCleaning = useCallback(() => {
    if (!draft.lastAppliedCleaning) return;
    void runCleanupPipeline(draft.lastAppliedCleaning, { skipContourDebounce: true });
  }, [draft.lastAppliedCleaning, runCleanupPipeline]);

  const applyManualCrop = useCallback(
    (manualCrop: NonNullable<WorkshopCleaningSettings["manualCrop"]>) => {
      clearContourDebounce();
      clearGenerateDebounce();
      pendingCleaningRef.current = null;

      const nextCleaning: WorkshopCleaningSettings = {
        ...draftRef.current.cleaning,
        useManualCrop: true,
        manualCrop,
        autoCrop: false,
      };
      updateDraftState((prev) => ({
        ...prev,
        cleaning: nextCleaning,
        importStep: resolveImportStepAfterCropValidated(),
        importDetection: prev.importDetection,
        cropAdjustOpen: false,
        userTopologyChoices: null,
        topologyDecision: prev.topologyDecision?.needsCrop
          ? {
              ...prev.topologyDecision,
              needsCrop: false,
              proposedCropRect: null,
            }
          : prev.topologyDecision,
        rasterCrop: prev.rasterCrop
          ? confirmRasterCrop(prev.rasterCrop, manualCrop)
          : prev.rasterCrop,
        previewStale:
          prev.previewStale ||
          isDisplayableWorkshopPreview(prev.lastValidPreview, prev.previewRevision),
      }));
      logSmartImportFlow("crop_confirmed", {
        sourceFileType: draftRef.current.sourceType,
        crop: manualCrop,
        physicalSizeMm: draftRef.current.sizeCm * 10,
        sessionId: draftRef.current.importSessionId,
      });
      void runCleanupPipeline(nextCleaning, { skipContourDebounce: true });
    },
    [clearContourDebounce, clearGenerateDebounce, runCleanupPipeline, updateDraftState],
  );

  const applyTopologyChoices = useCallback(
    async (result: { choices: UserTopologyChoices; manualCrop?: NonNullable<WorkshopCleaningSettings["manualCrop"]> }) => {
      const { choices, manualCrop } = result;
      let cleaning = draftRef.current.cleaning;
      if (manualCrop) {
        cleaning = {
          ...cleaning,
          useManualCrop: true,
          manualCrop,
          autoCrop: false,
        };
        updateDraftState((prev) => ({
          ...prev,
          cleaning,
          userTopologyChoices: null,
          importError: null,
          pipelineError: null,
        }));
      } else {
        updateDraftState((prev) => ({
          ...prev,
          userTopologyChoices: null,
          importError: null,
          pipelineError: null,
        }));
      }
      const fingerprint =
        draftRef.current.topologyDecision?.sourceFingerprint ??
        choices.sourceFingerprint;
      const confirmed: UserTopologyChoices = {
        ...choices,
        sourceFingerprint: fingerprint,
      };
      if (hasAppliedUserTopologyChoices(confirmed)) {
        updateDraftState((prev) => ({
          ...prev,
          userTopologyChoices: confirmed,
        }));
      }
      const ok = await runCleanupPipeline(cleaning, {
        skipContourDebounce: true,
        userTopologyChoices: hasAppliedUserTopologyChoices(confirmed)
          ? confirmed
          : null,
      });
      updateDraftState((prev) => {
        const topology = prev.topologyDecision;
        const nextStep = ok
          ? importStepAfterTopology({
              currentStep: "verify",
              topology,
              hasUserChoices: hasAppliedUserTopologyChoices(confirmed),
              cleaning,
            })
          : "verify";
        return {
          ...prev,
          importStep: nextStep,
          userTopologyChoices: ok && hasAppliedUserTopologyChoices(confirmed)
            ? confirmed
            : prev.userTopologyChoices,
          cleaning,
        };
      });
    },
    [runCleanupPipeline, updateDraftState],
  );

  const openCropAdjustFromCorrection = useCallback(() => {
    updateDraftState((prev) => {
      if (prev.sourceType !== "image") return prev;
      return { ...prev, cropAdjustOpen: true, correctionOpen: false };
    });
  }, [updateDraftState]);

  const closeCropAdjust = useCallback(() => {
    updateDraftState((prev) => ({ ...prev, cropAdjustOpen: false }));
  }, [updateDraftState]);

  const importFile = useCallback(
    async (file: File) => {
      contourIntentRevisionRef.current += 1;
      generateIntentRevisionRef.current += 1;
      abortAllPipelineJobs();
      clearContourDebounce();
      clearGenerateDebounce();

      const label = file.name.replace(/\.[^.]+$/i, "") || file.name;
      let widthMm = workshopSizeBoundsForTool("cutter").defaultCm * 10;
      let productType: ToolChoiceId = "cutter";

      updateDraftState((prev) => {
        const bounds = workshopSizeBoundsForTool(prev.toolType);
        const sizeCm = clampSizeCmForTool(prev.sizeCm || bounds.defaultCm, prev.toolType);
        widthMm = clampMaxDimensionMmForTool(Math.round(sizeCm * 10), prev.toolType);
        productType = prev.toolType;
        return {
          ...prev,
          hasDrawing: true,
          drawingLabel: file.name,
          projectName: label,
          analysisReady: false,
          importStatus: "analyzing",
          importError: null,
          preview: null,
          lastValidPreview: null,
          detectedContourUrl: null,
          sourcePreviewUrl: null,
          cleaning: { ...DEFAULT_WORKSHOP_CLEANING },
          lastAppliedCleaning: null,
          correctionOpen: false,
          manualCropOpen: false,
          importStep: "atelier",
          topologyDecision: null,
          userTopologyChoices: null,
          importDetection: null,
          rasterCrop: null,
          cropAdjustOpen: false,
          previewRevision: 0,
          contourRevision: 0,
          pipelineStatus: "idle",
          pipelineError: null,
          previewStale: false,
        };
      });

      const result = await importWorkshopDrawing(file, { widthMm, productType });

      if (
        !result.ok &&
        isTopologyPendingErrorCode(result.errorCode) &&
        result.topologyDecision?.needsUserConfirmation
      ) {
        const topology = result.topologyDecision;
        const sourceType = result.sourceType ?? inferSourceTypeFromFileName(file.name);
        updateDraftState((prev) => ({
          ...prev,
          importStatus: "ready",
          importError: null,
          analysisReady: true,
          importSessionId: result.sessionId ?? prev.importSessionId,
          preview: null,
          lastValidPreview: null,
          detectedContourUrl: null,
          sourcePreviewUrl: result.sourcePreviewUrl ?? null,
          sourceType,
          drawingLabel: file.name,
          projectName: label,
          hasDrawing: true,
          cleaning: { ...DEFAULT_WORKSHOP_CLEANING },
          lastAppliedCleaning: null,
          importStep: "verify",
          topologyDecision: topology,
          userTopologyChoices: null,
          importDetection: null,
          rasterCrop: null,
          cropAdjustOpen: false,
          correctionOpen: false,
          previewRevision: 0,
          contourRevision: 0,
          pipelineStatus: "ready",
          pipelineError: null,
          previewStale: false,
        }));
        if (result.sessionId) {
          recoveredPipelineSessionRef.current = null;
        }
        return { ok: true as const };
      }

      if (!result.ok) {
        const importError = resolveWorkshopImportUserMessage(result);
        updateDraftState((prev) => ({
          ...prev,
          importStatus: "error",
          importError,
          analysisReady: false,
          preview: null,
          lastValidPreview: null,
          hasDrawing: true,
          pipelineStatus: "error",
          pipelineError: result.error ?? null,
          previewStale: false,
          importDetection: null,
          rasterCrop: null,
          cropAdjustOpen: false,
        }));
        return { ok: false as const, error: importError };
      }

      const sourceType = result.sourceType ?? null;
      const requiresPreview = sourceType === "svg";
      if (requiresPreview && !result.preview) {
        const importError = resolveWorkshopImportUserMessage(result);
        updateDraftState((prev) => ({
          ...prev,
          importStatus: "error",
          importError,
          analysisReady: false,
          preview: null,
          lastValidPreview: null,
          hasDrawing: true,
          pipelineStatus: "error",
          pipelineError: result.error ?? null,
          previewStale: false,
          importDetection: null,
        }));
        return { ok: false as const, error: importError };
      }

      let detection = null;
      let sourceDimensions = { width: 1, height: 1 };
      if (sourceType === "image") {
        try {
          [detection, sourceDimensions] = await Promise.all([
            detectDrawingBboxFromFile(file),
            readRasterSourceDimensions(file),
          ]);
        } catch {
          detection = null;
        }
      }

      const route = routeImportAfterAnalysis(sourceType, detection);
      const topology =
        result.topologyDecision ?? result.preview?.topologyDecision ?? null;
      const hasUserChoices = hasAppliedUserTopologyChoices(result.userDecisions ?? null);
      const cleaning =
        sourceType === "image"
          ? cleaningSettingsForRasterImport(detection)
          : { ...DEFAULT_WORKSHOP_CLEANING };
      const importStep = importStepAfterTopology({
        currentStep: route.step,
        topology,
        hasUserChoices,
        cleaning,
      });
      const awaitingValidation = isRasterImportAwaitingValidation(importStep);
      const hasImportPreview = Boolean(result.preview?.modelUrl);

      logSmartImportFlow(awaitingValidation ? "crop_required" : "auto_approved", {
        sourceFileType: sourceType,
        crop: cleaning.manualCrop,
        physicalSizeMm: widthMm,
        sessionId: result.sessionId,
      });

      updateDraftState((prev) => ({
        ...prev,
        importStatus: "ready",
        importError: null,
        analysisReady: true,
        importSessionId: result.sessionId ?? null,
        preview: awaitingValidation
          ? null
          : result.preview
            ? alignPreviewWorkshopSize(result.preview, widthMm)
            : null,
        lastValidPreview: awaitingValidation
          ? null
          : result.preview
            ? alignPreviewWorkshopSize(result.preview, widthMm)
            : null,
        aspectRatio: awaitingValidation
          ? prev.aspectRatio
          : (aspectRatioFromPreview(result.preview) ?? prev.aspectRatio),
        previewRevision:
          hasImportPreview && sourceType === "svg" && !awaitingValidation ? 1 : 0,
        contourRevision:
          hasImportPreview && sourceType === "svg" && !awaitingValidation ? 1 : 0,
        detectedContourUrl: awaitingValidation
          ? null
          : (result.preview?.detectedContour?.svgUrl ?? null),
        sourceType,
        sourcePreviewUrl: result.sourcePreviewUrl ?? null,
        drawingLabel: file.name,
        projectName: label,
        hasDrawing: true,
        cleaning,
        lastAppliedCleaning: sourceType === "image" ? null : { ...DEFAULT_WORKSHOP_CLEANING },
        importStep,
        topologyDecision: topology,
        userTopologyChoices: result.userDecisions ?? null,
        importDetection: detection
          ? {
              confidence: detection.confidence,
              reason: detection.reason,
              reasons: detection.reasons,
              componentCount: detection.componentCount,
            }
          : null,
        rasterCrop:
          sourceType === "image" && cleaning.manualCrop
            ? createRasterCropState({
                sourceImageWidth: sourceDimensions.width,
                sourceImageHeight: sourceDimensions.height,
                crop: cleaning.manualCrop,
                autoDetectedCrop: detection?.bbox,
                confirmed: !awaitingValidation,
              })
            : null,
        cropAdjustOpen: false,
        correctionOpen: false,
        pipelineStatus: "idle",
        pipelineError: null,
        previewStale: false,
      }));

      if (route.startPipeline && importStep === "atelier") {
        const svgReady =
          sourceType === "svg" && !awaitingValidation && hasImportPreview;
        if (!svgReady) {
          void runCleanupPipeline(cleaning, { skipContourDebounce: true });
        }
      }

      if (result.sessionId) {
        recoveredPipelineSessionRef.current = null;
      }

      return { ok: true as const };
    },
    [abortAllPipelineJobs, clearContourDebounce, clearGenerateDebounce, runCleanupPipeline, updateDraftState],
  );

  const replaceDrawing = useCallback(() => {
    if (typeof document === "undefined") return;
    const input = document.createElement("input");
    input.type = "file";
    input.accept = ".svg,.png,.jpg,.jpeg,.webp,image/svg+xml,image/png,image/jpeg";
    input.onchange = () => {
      const file = input.files?.[0];
      if (file) void importFile(file);
    };
    input.click();
  }, [importFile]);

  const resetDrawing = useCallback(() => {
    contourIntentRevisionRef.current += 1;
    generateIntentRevisionRef.current += 1;
    abortAllPipelineJobs();
    clearContourDebounce();
    clearGenerateDebounce();
    updateDraftState(() => createDefaultWorkshopDraft());
  }, [abortAllPipelineJobs, clearContourDebounce, clearGenerateDebounce, updateDraftState]);

  const displayPreview = resolveWorkshopDisplayPreview(draft);

  const displayContourUrl =
    draft.detectedContourUrl && draft.contourRevision > 0
      ? withPreviewCacheBust(draft.detectedContourUrl, draft.contourRevision)
      : draft.detectedContourUrl;

  const resolvedSourcePreviewUrl = resolveWorkshopSourcePreviewUrl({
    sessionId: draft.importSessionId,
    sourceType: draft.sourceType,
    sourcePreviewUrl: draft.sourcePreviewUrl,
    drawingLabel: draft.drawingLabel,
  });

  const isPipelineBusy = isCleanupBusyStatus(draft.pipelineStatus);
  const isContourBusy = isContourBusyStatus(draft.pipelineStatus);
  const isWaitingForPreview = isWaitingForPreviewStatus(draft.pipelineStatus);
  const isGenerateBusy =
    isGenerateBusyStatus(draft.pipelineStatus) || isWaitingForPreview;

  return {
    draft,
    displayPreview,
    displayContourUrl,
    resolvedSourcePreviewUrl,
    isPipelineBusy,
    isContourBusy,
    isWaitingForPreview,
    isGenerateBusy,
    isRefiningPreview: draft.previewStale,
    hydrated,
    selectTool,
    selectMaterialIntent,
    selectSizeCm,
    updateDraft,
    importFile,
    replaceDrawing,
    resetDrawing,
    setCorrectionOpen,
    setManualCropOpen,
    updateCleaningSettings,
    applyCleaning: (cleaning: WorkshopCleaningSettings) =>
      runCleanupPipeline(cleaning, { skipContourDebounce: true }),
    retryCleaning,
    revertCleaning,
    applyManualCrop,
    applyTopologyChoices,
    openCropAdjustFromCorrection,
    closeCropAdjust,
    acknowledgePreviewRefined,
  };
}

export type UseWorkshopDraftReturn = ReturnType<typeof useWorkshopDraft>;
