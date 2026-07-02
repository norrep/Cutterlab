"use client";

import { createContext, useContext, useMemo, type ReactNode } from "react";
import {
  getRenderPreset,
  type RenderPreset,
  type RenderPresetId,
} from "@/features/product-viewer/config/render-presets";

const RenderPresetContext = createContext<RenderPreset | null>(null);

export function RenderPresetProvider({
  presetId = "hero",
  children,
}: {
  presetId?: RenderPresetId;
  children: ReactNode;
}) {
  const preset = useMemo(() => getRenderPreset(presetId), [presetId]);
  return (
    <RenderPresetContext.Provider value={preset}>{children}</RenderPresetContext.Provider>
  );
}

export function useRenderPreset(): RenderPreset {
  const preset = useContext(RenderPresetContext);
  if (!preset) {
    throw new Error("useRenderPreset must be used within RenderPresetProvider");
  }
  return preset;
}
