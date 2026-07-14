"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { compactCompanionBenefits } from "@/features/workshop/cutterlab-companion/companion-compact";
import {
  buildDecisionConsequenceMessages,
  type CompanionDecisionContext,
} from "@/features/workshop/cutterlab-companion/companion-consequence";
import {
  companionCopyForPhase,
  COMPANION_FIXED_HEIGHT_CLASS,
  padCompanionBenefitSlots,
  type CompanionPhase,
} from "@/features/workshop/cutterlab-companion/companion-phase";
import { companionMessagesKey } from "@/features/workshop/cutterlab-companion/companion-from-preview";
import type { CutterlabCompanionView } from "@/features/workshop/cutterlab-companion/cutterlab-companion-types";
import { cn } from "@/lib/cn";

interface CutterlabCompanionProps {
  view: CutterlabCompanionView | null;
  phase: CompanionPhase;
  decisions: CompanionDecisionContext;
}

const FADE_MS = 180;

function mergeCompanionBenefits(
  view: CutterlabCompanionView | null,
  decisions: CompanionDecisionContext,
  phase: CompanionPhase,
): string[] {
  const fromEngine = compactCompanionBenefits(view?.companionMessages ?? [], 3);
  if (phase === "greeting") {
    return padCompanionBenefitSlots([]);
  }

  const merged: string[] = [...fromEngine];
  if (merged.length < 3) {
    for (const message of buildDecisionConsequenceMessages(decisions)) {
      const compact = compactCompanionBenefits([message], 1)[0];
      if (!compact || merged.includes(compact)) continue;
      merged.push(compact);
      if (merged.length >= 3) break;
    }
  }

  return padCompanionBenefitSlots(compactCompanionBenefits(merged, 3));
}

export function CutterlabCompanion({ view, phase, decisions }: CutterlabCompanionProps) {
  const [displayView, setDisplayView] = useState<CutterlabCompanionView | null>(view);
  const [visible, setVisible] = useState(true);
  const displayKeyRef = useRef(companionMessagesKey(view));

  const copy = companionCopyForPhase(phase, decisions.toolType);
  const benefitSlots = useMemo(
    () => mergeCompanionBenefits(displayView, decisions, phase),
    [displayView, decisions, phase],
  );

  useEffect(() => {
    const nextKey = companionMessagesKey(view);
    if (displayKeyRef.current === nextKey) {
      setDisplayView(view);
      setVisible(true);
      return;
    }

    setVisible(false);
    const timer = window.setTimeout(() => {
      displayKeyRef.current = nextKey;
      setDisplayView(view);
      setVisible(true);
    }, FADE_MS);
    return () => window.clearTimeout(timer);
  }, [view]);

  return (
    <section
      data-component="cutterlab-companion"
      data-companion-phase={phase}
      aria-live="polite"
      className={cn(
        COMPANION_FIXED_HEIGHT_CLASS,
        "shrink-0 rounded-xl border border-foreground/[0.06] bg-foreground/[0.025] px-4 py-3 transition-opacity duration-[180ms] ease-out",
        visible ? "opacity-100" : "opacity-0",
      )}
    >
      <header className="flex min-h-[2.75rem] items-start gap-2">
        <span className="text-base leading-none" aria-hidden>
          {copy.emoji}
        </span>
        <div className="min-w-0">
          <h3 className="text-sm font-medium leading-snug text-foreground/85">{copy.title}</h3>
          {copy.subtitle ? (
            <p className="mt-0.5 text-xs leading-snug text-foreground/55">{copy.subtitle}</p>
          ) : null}
        </div>
      </header>

      <ul className="mt-2 space-y-1 pl-6" aria-label="Décisions prises par l'atelier">
        {benefitSlots.map((message, index) => (
          <li
            key={`${index}-${message || "empty"}`}
            className={cn(
              "flex min-h-[1.125rem] gap-2 text-xs leading-snug",
              message ? "text-foreground/65" : "text-transparent",
            )}
            aria-hidden={!message}
          >
            <span className={message ? "text-accent-lime/80" : "text-transparent"} aria-hidden>
              ✓
            </span>
            <span className="truncate">{message || "·"}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
