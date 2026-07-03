"use client";

import { useState } from "react";
import { CompositionTile } from "@/features/rendering/composition-board/CompositionTile";
import { COMPOSITION_BOARD_PRESETS } from "@/features/rendering/composition-board/composition-board-presets";

/** Planche contact A–J — 10 visions, pas 10 FOV. */
export function CompositionBoardPage() {
  const [blind, setBlind] = useState(false);

  return (
    <div
      data-page="composition-board"
      className="min-h-screen bg-background px-6 py-10 text-foreground"
    >
      <header className="mx-auto mb-10 max-w-5xl space-y-4">
        <p className="text-xs font-medium uppercase tracking-widest text-accent-lime/80">
          Directeur Artistique — planche contact
        </p>
        <h1 className="text-2xl font-semibold tracking-tight">
          10 intentions photographiques · étoile test
        </h1>
        <p className="max-w-2xl text-sm leading-relaxed text-foreground/60">
          Pas dix réglages de caméra — dix histoires. Certaines sont presque fausses.
          Luxe, dessin extrudé, prototype, macro, pictogramme, catalogue banal…
          Choisissez une <strong className="font-medium text-foreground/80">vision</strong>,
          pas une valeur de FOV.
        </p>
        <button
          type="button"
          onClick={() => setBlind((value) => !value)}
          className="rounded-lg border border-border/50 px-4 py-2 text-sm text-foreground/80 transition hover:border-accent-lime/40 hover:text-foreground"
        >
          {blind ? "Révéler les titres" : "Mode aveugle — composition seule"}
        </button>
      </header>

      <div
        data-composition-grid
        className="mx-auto grid max-w-6xl grid-cols-2 gap-6 sm:grid-cols-3 lg:grid-cols-5"
      >
        {COMPOSITION_BOARD_PRESETS.map((preset) => (
          <CompositionTile key={preset.id} preset={preset} blind={blind} />
        ))}
      </div>

      <p className="mx-auto mt-10 max-w-5xl text-center text-xs text-foreground/40">
        {blind
          ? "Sans les titres : reconnaissez-vous chaque proposition par sa composition seule ?"
          : "Test 1 seconde : quelle vision vous fait dire « j'ai reconnu mon dessin » ?"}
      </p>
    </div>
  );
}
