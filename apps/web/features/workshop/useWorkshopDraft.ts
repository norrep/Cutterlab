"use client";

import { useCallback, useEffect, useState } from "react";
import {
  createDefaultWorkshopDraft,
  WORKSHOP_DEPTH,
  WORKSHOP_STORAGE_KEY,
  type WorkshopDraft,
} from "@/features/workshop/workshop-types";
import type { ToolChoiceId } from "@/features/home/mock-data";

function readStoredDraft(): WorkshopDraft | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(WORKSHOP_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as WorkshopDraft;
    return { ...createDefaultWorkshopDraft(), ...parsed };
  } catch {
    return null;
  }
}

export function useWorkshopDraft() {
  const [draft, setDraft] = useState<WorkshopDraft>(createDefaultWorkshopDraft);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    const stored = readStoredDraft();
    if (stored) setDraft(stored);
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    window.localStorage.setItem(WORKSHOP_STORAGE_KEY, JSON.stringify(draft));
  }, [draft, hydrated]);

  const importDrawing = useCallback((label = "Mon dessin") => {
    setDraft((prev) => ({
      ...prev,
      hasDrawing: true,
      drawingLabel: label,
      previewStage: "drawing",
    }));
  }, []);

  const replaceDrawing = useCallback(() => {
    setDraft((prev) => ({
      ...prev,
      hasDrawing: false,
      drawingLabel: "",
      previewStage: "idle",
    }));
  }, []);

  const selectTool = useCallback((toolType: ToolChoiceId) => {
    setDraft((prev) => ({
      ...prev,
      toolType,
      depthMm: WORKSHOP_DEPTH[toolType].default,
      previewStage: prev.hasDrawing ? "contour" : prev.previewStage,
    }));
  }, []);

  const updateDraft = useCallback((patch: Partial<WorkshopDraft>) => {
    setDraft((prev) => {
      const next = { ...prev, ...patch };
      if (prev.hasDrawing && patch.previewStage === undefined) {
        if (
          patch.sizeCm !== undefined ||
          patch.depthMm !== undefined ||
          patch.solidity !== undefined ||
          patch.detailLevel !== undefined ||
          patch.brandMark !== undefined
        ) {
          next.previewStage = "preview3d";
        }
      }
      return next;
    });
  }, []);

  const setPreviewStage = useCallback((previewStage: WorkshopDraft["previewStage"]) => {
    setDraft((prev) => ({ ...prev, previewStage }));
  }, []);

  const prepareOrder = useCallback(() => {
    setDraft((prev) => ({
      ...prev,
      previewStage: prev.hasDrawing ? "final" : prev.previewStage,
    }));
  }, []);

  return {
    draft,
    hydrated,
    importDrawing,
    replaceDrawing,
    selectTool,
    updateDraft,
    setPreviewStage,
    prepareOrder,
  };
}

export type UseWorkshopDraftReturn = ReturnType<typeof useWorkshopDraft>;
