"use client";

import { useEffect, useRef } from "react";
import { useViewerStore } from "@/features/product-viewer/state/viewer-store";
import { useHeroMoment } from "@/features/workshop/hero-moment/HeroMomentContext";

/**
 * Sprint 4C.3 — passage animation → manipulation.
 * Remet les refs viewer (rotation modèle, motion caméra) sans toucher au cadrage Hero.
 */
export function HeroInteractionHandoff() {
  const { state } = useHeroMoment();
  const {
    modelRotationRad,
    modelRotationTargetRad,
    motionCancelRef,
    controlsRef,
  } = useViewerStore();
  const wasInteractiveRef = useRef(state.interactionEnabled);

  useEffect(() => {
    const wasInteractive = wasInteractiveRef.current;
    wasInteractiveRef.current = state.interactionEnabled;

    if (state.interactionEnabled && !wasInteractive) {
      motionCancelRef.current?.();
      motionCancelRef.current = null;
      modelRotationRad.current = 0;
      modelRotationTargetRad.current = 0;
      controlsRef.current?.update();
    }
  }, [
    state.interactionEnabled,
    controlsRef,
    modelRotationRad,
    modelRotationTargetRad,
    motionCancelRef,
  ]);

  return null;
}
