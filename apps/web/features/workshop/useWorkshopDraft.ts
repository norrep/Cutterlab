"use client";

import { useCallback, useEffect, useState } from "react";
import {
  createDefaultWorkshopDraft,
  WORKSHOP_STORAGE_KEY,
  type UseCaseId,
  type WorkshopDraft,
} from "@/features/workshop/workshop-types";
import type { ToolChoiceId } from "@/features/home/mock-data";

function readStoredDraft(): WorkshopDraft | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(WORKSHOP_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<WorkshopDraft>;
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
    // Hydratation localStorage après montage client (évite le mismatch SSR).
    // eslint-disable-next-line react-hooks/set-state-in-effect -- lecture localStorage post-mount
    if (stored) setDraft(stored);
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    window.localStorage.setItem(WORKSHOP_STORAGE_KEY, JSON.stringify(draft));
  }, [draft, hydrated]);

  const selectTool = useCallback((toolType: ToolChoiceId) => {
    setDraft((prev) => ({ ...prev, toolType }));
  }, []);

  const selectUseCase = useCallback((useCase: UseCaseId) => {
    setDraft((prev) => ({ ...prev, useCase }));
  }, []);

  const updateDraft = useCallback((patch: Partial<WorkshopDraft>) => {
    setDraft((prev) => ({ ...prev, ...patch }));
  }, []);

  const replaceDrawing = useCallback((label = "Feuille botanique") => {
    setDraft((prev) => ({
      ...prev,
      hasDrawing: true,
      drawingLabel: label,
      projectName: label,
      analysisReady: true,
    }));
  }, []);

  return {
    draft,
    hydrated,
    selectTool,
    selectUseCase,
    updateDraft,
    replaceDrawing,
  };
}

export type UseWorkshopDraftReturn = ReturnType<typeof useWorkshopDraft>;
