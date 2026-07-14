"use client";

import { createContext, useContext, type ReactNode } from "react";
import {
  type PreviewActivity,
  resolvePreviewActivity,
} from "@/features/workshop/preview-activity/preview-activity-types";
import type { WorkshopPreviewPipelineStatus } from "@/features/workshop/workshop-types";

interface PreviewActivityContextValue {
  activity: PreviewActivity;
  previewStale: boolean;
}

const PreviewActivityContext = createContext<PreviewActivityContextValue>({
  activity: "idle",
  previewStale: false,
});

interface PreviewActivityProviderProps {
  pipelineStatus: WorkshopPreviewPipelineStatus;
  previewStale: boolean;
  children: ReactNode;
}

export function PreviewActivityProvider({
  pipelineStatus,
  previewStale,
  children,
}: PreviewActivityProviderProps) {
  const activity = resolvePreviewActivity(previewStale, pipelineStatus);

  return (
    <PreviewActivityContext.Provider value={{ activity, previewStale }}>
      {children}
    </PreviewActivityContext.Provider>
  );
}

export function usePreviewActivity(): PreviewActivity {
  return useContext(PreviewActivityContext).activity;
}

export function usePreviewStale(): boolean {
  return useContext(PreviewActivityContext).previewStale;
}
