"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { computeHeroMomentState } from "@/features/workshop/hero-moment/compute-hero-moment-state";
import { HERO_MOMENT_TIMING } from "@/features/workshop/hero-moment/hero-moment-config";
import type { HeroAnimationMode, HeroMomentState } from "@/features/workshop/hero-moment/hero-moment-types";

interface HeroMomentContextValue {
  state: HeroMomentState;
  start: () => void;
  reset: () => void;
  contourPoints: string | null;
  contourViewBoxWidth: number;
  contourViewBoxHeight: number;
  /** Atelier — base Y180 + inversion du geste de rotation envol. */
  workshopModelRotateY180: boolean;
  animationMode: HeroAnimationMode;
}

const idleState = computeHeroMomentState(-1, false, false);

const HeroMomentContext = createContext<HeroMomentContextValue | null>(null);

interface HeroMomentProviderProps {
  children: ReactNode;
  enabled: boolean;
  /** Déclenchement quand la caméra est cadrée */
  armed: boolean;
  /** Sprint 5.1 — contour détecté (points SVG normalisés). */
  contourPoints?: string | null;
  contourViewBoxWidth?: number;
  contourViewBoxHeight?: number;
  /** Atelier — lame vers l'utilisateur (inverse le pitch envol). */
  workshopModelRotateY180?: boolean;
  /** Phase 2 — animation shader mesh unique vs multi-régions. */
  animationMode?: HeroAnimationMode;
  onComplete?: () => void;
}

export function HeroMomentProvider({
  children,
  enabled,
  armed,
  contourPoints = null,
  contourViewBoxWidth = 200,
  contourViewBoxHeight = 200,
  workshopModelRotateY180 = false,
  animationMode = "multi_region",
  onComplete,
}: HeroMomentProviderProps) {
  const [elapsedMs, setElapsedMs] = useState(-1);
  const [running, setRunning] = useState(false);
  const rafRef = useRef<number | null>(null);
  const startAtRef = useRef(0);
  const completedRef = useRef(false);

  const reset = useCallback(() => {
    if (rafRef.current != null) cancelAnimationFrame(rafRef.current);
    rafRef.current = null;
    startAtRef.current = 0;
    completedRef.current = false;
    setRunning(false);
    setElapsedMs(-1);
  }, []);

  const start = useCallback(() => {
    if (!enabled || running) return;
    completedRef.current = false;
    setRunning(true);
    startAtRef.current = performance.now();
    setElapsedMs(0);
  }, [enabled, running]);

  useEffect(() => {
    if (!enabled) {
      reset();
      return;
    }
    if (armed && !running && elapsedMs < 0) {
      start();
    }
  }, [armed, enabled, elapsedMs, reset, running, start]);

  useEffect(() => {
    if (!running) return;

    const tick = (now: number) => {
      const elapsed = now - startAtRef.current;
      setElapsedMs(elapsed);

      if (elapsed >= HERO_MOMENT_TIMING.endPause) {
        setRunning(false);
        if (!completedRef.current) {
          completedRef.current = true;
          onComplete?.();
        }
        return;
      }

      rafRef.current = requestAnimationFrame(tick);
    };

    rafRef.current = requestAnimationFrame(tick);
    return () => {
      if (rafRef.current != null) cancelAnimationFrame(rafRef.current);
    };
  }, [running, onComplete]);

  const state = useMemo(
    () =>
      computeHeroMomentState(
        elapsedMs,
        enabled,
        enabled && elapsedMs >= 0,
        animationMode,
      ),
    [animationMode, elapsedMs, enabled],
  );

  const value = useMemo<HeroMomentContextValue>(
    () => ({
      state: enabled ? state : idleState,
      start,
      reset,
      contourPoints: contourPoints?.trim() ? contourPoints : null,
      contourViewBoxWidth,
      contourViewBoxHeight,
      workshopModelRotateY180,
      animationMode,
    }),
    [
      animationMode,
      contourPoints,
      contourViewBoxWidth,
      contourViewBoxHeight,
      enabled,
      reset,
      start,
      state,
      workshopModelRotateY180,
    ],
  );

  return (
    <HeroMomentContext.Provider value={value}>{children}</HeroMomentContext.Provider>
  );
}

export function useHeroMoment(): HeroMomentContextValue {
  const ctx = useContext(HeroMomentContext);
  if (!ctx) {
    return {
      state: idleState,
      start: () => {},
      reset: () => {},
      contourPoints: null,
      contourViewBoxWidth: 200,
      contourViewBoxHeight: 200,
      workshopModelRotateY180: false,
      animationMode: "multi_region",
    };
  }
  return ctx;
}
