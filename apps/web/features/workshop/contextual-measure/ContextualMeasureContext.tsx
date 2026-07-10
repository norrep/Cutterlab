"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { CONTEXTUAL_MEASURE_CONFIG } from "@/features/workshop/contextual-measure/contextual-measure-config";
import {
  shouldShowContextualMeasure,
  stepContextualMeasureOpacity,
} from "@/features/workshop/contextual-measure/animate-contextual-measure-opacity";

interface ContextualMeasureContextValue {
  opacity: number;
  pinned: boolean;
  animationGeneration: number;
  /** Valeur slider — prioritaire sur le manifest preview pour le label. */
  liveMaxDimensionMm: number | null;
  setLiveMaxDimensionMm: (maxDimensionMm: number) => void;
  beginSizeAdjust: () => void;
  pulseSizeAdjust: () => void;
  endSizeAdjust: () => void;
  setMeasurePinned: (pinned: boolean) => void;
}

const ContextualMeasureContext = createContext<ContextualMeasureContextValue>({
  opacity: 0,
  pinned: false,
  animationGeneration: 0,
  liveMaxDimensionMm: null,
  setLiveMaxDimensionMm: () => {},
  beginSizeAdjust: () => {},
  pulseSizeAdjust: () => {},
  endSizeAdjust: () => {},
  setMeasurePinned: () => {},
});

export function ContextualMeasureProvider({ children }: { children: ReactNode }) {
  const [opacity, setOpacity] = useState(0);
  const [pinned, setPinned] = useState(false);
  const [animationGeneration, setAnimationGeneration] = useState(0);
  const [liveMaxDimensionMm, setLiveMaxDimensionMmState] = useState<number | null>(null);
  const opacityRef = useRef(0);
  const engagedRef = useRef(false);
  const holdUntilRef = useRef(0);

  const bumpAnimation = useCallback(() => {
    setAnimationGeneration((generation) => generation + 1);
  }, []);

  const extendHold = useCallback(() => {
    holdUntilRef.current =
      performance.now() + CONTEXTUAL_MEASURE_CONFIG.holdAfterChangeMs;
  }, []);

  const setEngaged = useCallback(
    (engaged: boolean) => {
      engagedRef.current = engaged;
      if (engaged) extendHold();
    },
    [extendHold],
  );

  const beginSizeAdjust = useCallback(() => {
    setEngaged(true);
    bumpAnimation();
  }, [bumpAnimation, setEngaged]);

  const pulseSizeAdjust = useCallback(() => {
    extendHold();
    bumpAnimation();
  }, [bumpAnimation, extendHold]);

  const endSizeAdjust = useCallback(() => {
    setEngaged(false);
  }, [setEngaged]);

  const setMeasurePinned = useCallback((next: boolean) => {
    setPinned(next);
  }, []);

  const setLiveMaxDimensionMm = useCallback((maxDimensionMm: number) => {
    setLiveMaxDimensionMmState(maxDimensionMm);
  }, []);

  useEffect(() => {
    let frame = 0;
    let lastTime = performance.now();

    const tick = (now: number) => {
      const deltaMs = Math.min(48, now - lastTime);
      lastTime = now;

      const visible = shouldShowContextualMeasure(
        engagedRef.current,
        holdUntilRef.current,
        now,
      );
      const next = stepContextualMeasureOpacity(
        opacityRef.current,
        visible,
        deltaMs,
      );

      if (Math.abs(next - opacityRef.current) > 0.001) {
        opacityRef.current = next;
        setOpacity(next);
      }

      frame = requestAnimationFrame(tick);
    };

    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, []);

  return (
    <ContextualMeasureContext.Provider
      value={{
        opacity,
        pinned,
        animationGeneration,
        liveMaxDimensionMm,
        setLiveMaxDimensionMm,
        beginSizeAdjust,
        pulseSizeAdjust,
        endSizeAdjust,
        setMeasurePinned,
      }}
    >
      {children}
    </ContextualMeasureContext.Provider>
  );
}

export function useContextualMeasureOpacity(): number {
  return useContext(ContextualMeasureContext).opacity;
}

export function useContextualMeasurePinned(): boolean {
  return useContext(ContextualMeasureContext).pinned;
}

export function useContextualMeasureDisplayOpacity(): number {
  const { opacity, pinned } = useContext(ContextualMeasureContext);
  return pinned ? 1 : opacity;
}

export function useContextualMeasureAnimationGeneration(): number {
  return useContext(ContextualMeasureContext).animationGeneration;
}

export function useContextualMeasureLiveMaxDimensionMm(): number | null {
  return useContext(ContextualMeasureContext).liveMaxDimensionMm;
}

export function useContextualMeasureTriggers(): Pick<
  ContextualMeasureContextValue,
  | "beginSizeAdjust"
  | "pulseSizeAdjust"
  | "endSizeAdjust"
  | "setMeasurePinned"
  | "setLiveMaxDimensionMm"
> {
  const {
    beginSizeAdjust,
    pulseSizeAdjust,
    endSizeAdjust,
    setMeasurePinned,
    setLiveMaxDimensionMm,
  } = useContext(ContextualMeasureContext);

  return {
    beginSizeAdjust,
    pulseSizeAdjust,
    endSizeAdjust,
    setMeasurePinned,
    setLiveMaxDimensionMm,
  };
}
