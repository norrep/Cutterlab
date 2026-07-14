"use client";

import { useEffect, useRef, useState } from "react";
import type { AtelierCompanionBrief } from "@/features/workshop/atelier-companion/atelier-companion-types";
import { cn } from "@/lib/cn";

interface AtelierCompanionProps {
  brief: AtelierCompanionBrief | null;
}

const FADE_MS = 180;
const DESC_CROSSFADE_MS = 140;

function scheduleFadeUpdate(update: () => void, delayMs = 0) {
  return window.setTimeout(update, delayMs);
}

function continuityKey(brief: AtelierCompanionBrief | null): string | null {
  if (!brief) return null;
  return brief.continuityKey ?? brief.title;
}

export function AtelierCompanion({ brief }: AtelierCompanionProps) {
  const [displayBrief, setDisplayBrief] = useState<AtelierCompanionBrief | null>(brief);
  const [visible, setVisible] = useState(Boolean(brief));
  const [descVisible, setDescVisible] = useState(true);
  const activeContinuityRef = useRef<string | null>(continuityKey(brief));
  const displayBriefRef = useRef(displayBrief);
  displayBriefRef.current = displayBrief;

  useEffect(() => {
    let fadeTimer: number | undefined;
    let clearTimer: number | undefined;
    let descTimer: number | undefined;

    if (!brief) {
      fadeTimer = scheduleFadeUpdate(() => {
        setVisible(false);
        setDescVisible(false);
        clearTimer = scheduleFadeUpdate(() => {
          activeContinuityRef.current = null;
          setDisplayBrief(null);
        }, FADE_MS);
      });
      return () => {
        if (fadeTimer) window.clearTimeout(fadeTimer);
        if (clearTimer) window.clearTimeout(clearTimer);
      };
    }

    const nextKey = continuityKey(brief);
    const sameSession = activeContinuityRef.current === nextKey;

    if (sameSession) {
      if (displayBriefRef.current?.description !== brief.description) {
        setDescVisible(false);
        descTimer = scheduleFadeUpdate(() => {
          setDisplayBrief(brief);
          setDescVisible(true);
        }, DESC_CROSSFADE_MS);
      } else {
        setDisplayBrief(brief);
      }
      setVisible(true);
      return () => {
        if (descTimer) window.clearTimeout(descTimer);
      };
    }

    if (activeContinuityRef.current === null) {
      activeContinuityRef.current = nextKey;
      fadeTimer = scheduleFadeUpdate(() => {
        setDisplayBrief(brief);
        setDescVisible(true);
        setVisible(true);
      });
      return () => {
        if (fadeTimer) window.clearTimeout(fadeTimer);
      };
    }

    fadeTimer = scheduleFadeUpdate(() => {
      setVisible(false);
      setDescVisible(false);
    });
    clearTimer = scheduleFadeUpdate(() => {
      activeContinuityRef.current = nextKey;
      setDisplayBrief(brief);
      setDescVisible(true);
      setVisible(true);
    }, FADE_MS);

    return () => {
      if (fadeTimer) window.clearTimeout(fadeTimer);
      if (clearTimer) window.clearTimeout(clearTimer);
    };
  }, [brief]);

  if (!displayBrief) return null;

  return (
    <div
      data-component="atelier-companion"
      data-continuity={displayBrief.continuityKey ?? displayBrief.title}
      className="pointer-events-none absolute inset-x-0 bottom-0 z-20"
    >
      <div
        className={cn(
          "h-24 bg-gradient-to-t from-foreground/[0.04] to-transparent transition-opacity duration-[180ms] ease-out",
          visible ? "opacity-100" : "opacity-0",
        )}
        aria-hidden
      />
      <div
        aria-live="polite"
        aria-atomic="false"
        className={cn(
          "absolute bottom-0 left-0 px-5 pb-5 transition-opacity duration-[180ms] ease-out",
          visible ? "opacity-100" : "opacity-0",
        )}
      >
        <p className="text-[13px] font-medium leading-snug text-foreground/75">{displayBrief.title}</p>
        <div className="my-1.5 h-px w-6 max-w-6 bg-foreground/[0.11]" aria-hidden />
        <p
          className={cn(
            "max-w-[220px] text-xs leading-relaxed text-foreground/45 transition-opacity duration-[140ms] ease-out",
            descVisible ? "opacity-100" : "opacity-0",
          )}
        >
          {displayBrief.description}
        </p>
      </div>
    </div>
  );
}
