"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import type { ToolChoiceId } from "@/features/home/mock-data";
import {
  companionFromPreview,
  companionMessagesKey,
} from "@/features/workshop/cutterlab-companion/companion-from-preview";
import type { CutterlabCompanionView } from "@/features/workshop/cutterlab-companion/cutterlab-companion-types";
import { CUTTERLAB_COMPANION_INTRO_FALLBACK } from "@/features/workshop/cutterlab-companion/cutterlab-companion-types";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import type {
  MaterialIntentId,
  WorkshopCleaningSettings,
} from "@/features/workshop/workshop-types";
import { maxDimensionMmFromSizeCm } from "@/features/workshop/workshop-types";

interface UseCutterlabCompanionOptions {
  materialIntent: MaterialIntentId | null;
  sizeCm: number;
  toolType: ToolChoiceId;
  cleaning: WorkshopCleaningSettings;
  preview: PreviewAssetView | null;
  previewRevision: number;
}

interface CompanionApiResponse {
  ok: boolean;
  companionIntro?: string;
  companionMessages?: string[];
  lowConfidenceNote?: string;
  error?: string;
}

export function useCutterlabCompanion({
  materialIntent,
  sizeCm,
  toolType,
  cleaning,
  preview,
  previewRevision,
}: UseCutterlabCompanionOptions): CutterlabCompanionView | null {
  const [remoteView, setRemoteView] = useState<CutterlabCompanionView | null>(null);
  const requestIdRef = useRef(0);

  const manifestView = useMemo(() => companionFromPreview(preview), [preview]);

  useEffect(() => {
    if (!materialIntent) {
      setRemoteView(null);
      return;
    }

    if (process.env.NODE_ENV === "development") {
      console.info(`[companion] refresh material=${materialIntent} tool=${toolType}`);
    }

    const requestId = ++requestIdRef.current;
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      const widthMm = maxDimensionMmFromSizeCm(sizeCm);
      try {
        const response = await fetch("/api/workshop/companion", {
          method: "POST",
          headers: { "Content-Type": "application/json; charset=utf-8" },
          signal: controller.signal,
          body: JSON.stringify({
            widthMm,
            productType: toolType,
            materialIntent,
            cleaning: {
              denoise: cleaning.denoise,
              smooth: cleaning.smooth,
            },
          }),
        });
        const payload = (await response.json()) as CompanionApiResponse;
        if (requestId !== requestIdRef.current) return;
        if (!payload.ok || !payload.companionMessages?.length) {
          setRemoteView(null);
          return;
        }
        setRemoteView({
          intro: payload.companionIntro ?? CUTTERLAB_COMPANION_INTRO_FALLBACK,
          companionMessages: payload.companionMessages,
          lowConfidenceNote: payload.lowConfidenceNote ?? null,
        });
      } catch {
        if (requestId !== requestIdRef.current) return;
        if (!controller.signal.aborted) {
          setRemoteView(null);
        }
      }
    }, 220);

    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [materialIntent, sizeCm, toolType, cleaning.denoise, cleaning.smooth, previewRevision]);

  return remoteView ?? manifestView;
}

export { companionMessagesKey };
