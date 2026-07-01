"use client";

import {
  estimateMockPriceEur,
  labelForToolType,
  labelForUseCase,
  type WorkshopDraft,
} from "@/features/workshop/workshop-types";

interface OrderSummaryProps {
  draft: WorkshopDraft;
}

const INCLUDED_ITEMS = [
  "Vérification du dessin",
  "Fabrication française",
  "Impression 3D",
  "Contrôle qualité",
  "Expédition sous 48 h",
] as const;

export function OrderSummary({ draft }: OrderSummaryProps) {
  const price = estimateMockPriceEur();

  return (
    <div
      data-component="order-summary"
      className="space-y-5 rounded-card border border-border bg-background p-5 md:p-6"
    >
      <h3 className="text-base font-semibold text-foreground">Votre outil</h3>

      <dl className="space-y-2.5 text-sm">
        <div className="flex justify-between gap-4">
          <dt className="text-foreground/55">Type</dt>
          <dd className="font-medium text-foreground">
            {labelForToolType(draft.toolType)}
          </dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-foreground/55">Taille</dt>
          <dd className="font-medium text-foreground">{draft.sizeCm} cm</dd>
        </div>
        {draft.useCase ? (
          <div className="flex justify-between gap-4">
            <dt className="text-foreground/55">Usage</dt>
            <dd className="font-medium text-foreground">
              {labelForUseCase(draft.useCase)}
            </dd>
          </div>
        ) : null}
        <div className="flex justify-between gap-4 border-t border-border/60 pt-3">
          <dt className="text-foreground/55">Prix estimé</dt>
          <dd className="text-lg font-semibold text-foreground">
            {price.toFixed(2).replace(".", ",")} €
          </dd>
        </div>
      </dl>

      <div className="space-y-2">
        <p className="text-xs font-semibold uppercase tracking-wider text-foreground/45">
          Inclus
        </p>
        <ul className="space-y-1.5 text-sm text-foreground/65">
          {INCLUDED_ITEMS.map((item) => (
            <li key={item} className="flex items-start gap-2">
              <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-accent-lime" />
              {item}
            </li>
          ))}
        </ul>
      </div>

      <button
        type="button"
        data-component="order-cta"
        className="w-full rounded-button border border-accent-lime/50 bg-accent-lime px-6 py-4 text-sm font-semibold text-foreground shadow-elevated transition-all hover:border-accent-lime hover:bg-accent-lime-hover hover:shadow-[0_6px_20px_rgba(197,239,0,0.25)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-lime"
      >
        Commander cet outil →
      </button>

      <p className="text-center text-xs leading-relaxed text-foreground/50">
        Paiement après validation · Annulation possible
      </p>
    </div>
  );
}
