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
import { PRODUCTION_STATIC_LEVITATION } from "@/features/workshop/hero-moment/production-static-levitation-config";
import type { DevRevealControl } from "@/features/workshop/hero-moment/preview-v2-reveal-dev-control";
import type { HeroAnimationMode, HeroMomentState } from "@/features/workshop/hero-moment/hero-moment-types";

interface HeroMomentContextValue {
  state: HeroMomentState;
  start: () => void;
  reset: () => void;
  contourPoints: string | null;
  contourViewBoxWidth: number;
  contourViewBoxHeight: number;
  workshopModelRotateY180: boolean;
  animationMode: HeroAnimationMode;
  armed: boolean;
  devRevealControl?: DevRevealControl;
  reducedMotion: boolean;
}

const idleState = computeHeroMomentState(-1, false, false);

const HeroMomentContext = createContext<HeroMomentContextValue | null>(null);

interface HeroMomentProviderProps {
  children: ReactNode;
  enabled: boolean;
  armed: boolean;
  contourPoints?: string | null;
  contourViewBoxWidth?: number;
  contourViewBoxHeight?: number;
  workshopModelRotateY180?: boolean;
  animationMode?: HeroAnimationMode;
  devRevealControl?: DevRevealControl;
  onComplete?: () => void;
}

function resolveReducedMotionPreference(): boolean {
  if (typeof window === "undefined") return false;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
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
  devRevealControl,
  onComplete,
}: HeroMomentProviderProps) {
  const [elapsedMs, setElapsedMs] = useState(-1);
  const [running, setRunning] = useState(false);
  const [reducedMotion] = useState(resolveReducedMotionPreference);
  const rafRef = useRef<number | null>(null);
  const startAtRef = useRef(0);
  const completedRef = useRef(false);
  const lastReplayNonceRef = useRef(0);

  const playbackSpeed = devRevealControl?.playbackSpeed ?? 1;
  const manualElapsedMs = devRevealControl?.manualElapsedMs ?? null;
  const devPaused = devRevealControl?.paused ?? false;

  const durationMs = useMemo(() => {
    if (animationMode !== "production_static") return HERO_MOMENT_TIMING.endPause;
    if (reducedMotion) return PRODUCTION_STATIC_LEVITATION.reducedMotionMs;
    return PRODUCTION_STATIC_LEVITATION.complete;
  }, [animationMode, reducedMotion]);

  const reset = useCallback(() => {
    if (rafRef.current != null) cancelAnimationFrame(rafRef.current);
    rafRef.current = null;
    startAtRef.current = 0;
    completedRef.current = false;
    setRunning(false);
    setElapsedMs(-1);
  }, []);

  const start = useCallback(() => {
    if (!enabled || running || devPaused || manualElapsedMs != null) return;
    completedRef.current = false;
    setRunning(true);
    startAtRef.current = performance.now();
    setElapsedMs(0);
  }, [devPaused, enabled, manualElapsedMs, running]);

  useEffect(() => {
    if (!enabled) {
      reset();
      return;
    }
    if (manualElapsedMs != null) {
      if (rafRef.current != null) cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
      setRunning(false);
      setElapsedMs(manualElapsedMs);
      return;
    }
    if (armed && !running && elapsedMs < 0 && !devPaused) {
      const delay =
        animationMode === "production_static"
          ? PRODUCTION_STATIC_LEVITATION.startDelayMs
          : 0;
      const timer = window.setTimeout(() => start(), delay);
      return () => window.clearTimeout(timer);
    }
  }, [
    animationMode,
    armed,
    devPaused,
    elapsedMs,
    enabled,
    manualElapsedMs,
    reset,
    running,
    start,
  ]);

  useEffect(() => {
    const replayNonce = devRevealControl?.replayNonce ?? 0;
    if (replayNonce <= 0 || replayNonce === lastReplayNonceRef.current) return;
    lastReplayNonceRef.current = replayNonce;
    reset();
    if (manualElapsedMs != null) {
      setElapsedMs(manualElapsedMs);
      return;
    }
    if (armed && !devPaused) {
      const delay =
        animationMode === "production_static"
          ? PRODUCTION_STATIC_LEVITATION.startDelayMs
          : 0;
      const timer = window.setTimeout(() => start(), delay);
      return () => window.clearTimeout(timer);
    }
  }, [
    animationMode,
    armed,
    devPaused,
    devRevealControl?.replayNonce,
    manualElapsedMs,
    reset,
    start,
  ]);

  useEffect(() => {
    if (!running || manualElapsedMs != null || devPaused) return;

    const tick = (now: number) => {
      const elapsed = (now - startAtRef.current) * playbackSpeed;
      setElapsedMs(elapsed);

      if (elapsed >= durationMs) {
        setElapsedMs(durationMs);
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
  }, [devPaused, durationMs, manualElapsedMs, onComplete, playbackSpeed, running]);

  const effectiveElapsedMs = manualElapsedMs ?? elapsedMs;
  const effectiveActive = enabled && effectiveElapsedMs >= 0;

  const state = useMemo(
    () =>
      computeHeroMomentState(
        effectiveElapsedMs,
        enabled,
        effectiveActive,
        animationMode,
        {
          reducedMotion: animationMode === "production_static" ? reducedMotion : false,
          workshopRotateY180: workshopModelRotateY180,
        },
      ),
    [
      animationMode,
      effectiveActive,
      effectiveElapsedMs,
      enabled,
      reducedMotion,
      workshopModelRotateY180,
    ],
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
      armed,
      devRevealControl,
      reducedMotion,
    }),
    [
      animationMode,
      armed,
      contourPoints,
      contourViewBoxWidth,
      contourViewBoxHeight,
      devRevealControl,
      enabled,
      reducedMotion,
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
      armed: false,
      reducedMotion: false,
    };
  }
  return ctx;
}
