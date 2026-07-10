"use client";

import { useEffect } from "react";
import { useContextualMeasureTriggers } from "@/features/workshop/contextual-measure/ContextualMeasureContext";
import { maxDimensionMmFromSizeCm } from "@/features/workshop/workshop-types";

/** Synchronise la taille slider avec le label de mesure 3D. */
export function ContextualMeasureSizeSync({ sizeCm }: { sizeCm: number }) {
  const { setLiveMaxDimensionMm } = useContextualMeasureTriggers();

  useEffect(() => {
    setLiveMaxDimensionMm(maxDimensionMmFromSizeCm(sizeCm));
  }, [setLiveMaxDimensionMm, sizeCm]);

  return null;
}
