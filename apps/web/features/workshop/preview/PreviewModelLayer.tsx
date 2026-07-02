"use client";

import { Suspense, useEffect } from "react";
import { PreviewFallbackModel } from "@/features/workshop/preview/PreviewFallbackModel";
import { PreviewModelErrorBoundary } from "@/features/workshop/preview/PreviewModelErrorBoundary";
import { PreviewStlModel } from "@/features/workshop/preview/PreviewStlModel";
import type { PreviewLoadStatus } from "@/features/workshop/preview/preview-config";
import { previewDebugLog } from "@/features/workshop/preview/preview-utils";

interface PreviewModelLayerProps {
  url: string;
  onStatusChange?: (status: PreviewLoadStatus, detail?: string) => void;
  onModelReady?: () => void;
}

function LoadingState({
  onStatusChange,
}: {
  onStatusChange?: PreviewModelLayerProps["onStatusChange"];
}) {
  useEffect(() => {
    onStatusChange?.("loading");
  }, [onStatusChange]);

  return null;
}

function StlModelState({
  url,
  onStatusChange,
  onModelReady,
}: {
  url: string;
  onStatusChange?: PreviewModelLayerProps["onStatusChange"];
  onModelReady?: () => void;
}) {
  return (
    <PreviewStlModel
      url={url}
      onLoaded={() => {
        onStatusChange?.("loaded-stl");
        onModelReady?.();
      }}
    />
  );
}

function ErrorFallback({
  onStatusChange,
  onModelReady,
}: {
  onStatusChange?: PreviewModelLayerProps["onStatusChange"];
  onModelReady?: () => void;
}) {
  useEffect(() => {
    previewDebugLog("fallback", "STL indisponible — géométrie simple affichée");
    onStatusChange?.("loaded-fallback", "STL Python indisponible — fallback simple");
    onModelReady?.();
  }, [onStatusChange, onModelReady]);

  return <PreviewFallbackModel />;
}

export function PreviewModelLayer({
  url,
  onStatusChange,
  onModelReady,
}: PreviewModelLayerProps) {
  useEffect(() => {
    previewDebugLog("preview source", url, "(moteur Python → scripts/generate_preview_sample.py)");
  }, [url]);

  return (
    <PreviewModelErrorBoundary
      fallback={
        <ErrorFallback onStatusChange={onStatusChange} onModelReady={onModelReady} />
      }
      onError={(error) => onStatusChange?.("error", error.message)}
    >
      <Suspense fallback={<LoadingState onStatusChange={onStatusChange} />}>
        <StlModelState
          url={url}
          onStatusChange={onStatusChange}
          onModelReady={onModelReady}
        />
      </Suspense>
    </PreviewModelErrorBoundary>
  );
}
