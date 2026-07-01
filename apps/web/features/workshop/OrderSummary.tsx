"use client";

import {
  estimateMockPriceEur,
  labelForToolType,
  WORKSHOP_DEPTH,
  type WorkshopDraft,
} from "@/features/workshop/workshop-types";
import { WorkshopSection } from "@/features/workshop/WorkshopSection";

interface OrderSummaryProps {
  draft: WorkshopDraft;
  orderPrepared?: boolean;
  onPrepareOrder: () => void;
}

export function OrderSummary({ draft, orderPrepared = false, onPrepareOrder }: OrderSummaryProps) {
  const canOrder = draft.hasDrawing;
  const price = estimateMockPriceEur(draft);
  const depthLabel = WORKSHOP_DEPTH[draft.toolType].label;

  return (
    <WorkshopSection
      step={4}
      title="Votre outil"
      description="Récapitulatif avant de préparer la commande — aucun paiement pour l’instant."
    >
      <div
        data-component="order-summary"
        className="space-y-5 rounded-card border border-accent-lime/25 bg-accent-lime/5 p-5 md:p-6"
      >
        <dl className="space-y-3 text-sm">
          <div className="flex justify-between gap-4">
            <dt className="text-foreground/60">Dessin</dt>
            <dd className="font-medium text-foreground">
              {draft.hasDrawing ? draft.drawingLabel || "Importé" : "—"}
            </dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-foreground/60">Type</dt>
            <dd className="font-medium text-foreground">
              {labelForToolType(draft.toolType)}
            </dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-foreground/60">Taille</dt>
            <dd className="font-medium text-foreground">{draft.sizeCm} cm</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-foreground/60">{depthLabel}</dt>
            <dd className="font-medium text-foreground">{draft.depthMm} mm</dd>
          </div>
          {draft.brandMark ? (
            <div className="flex justify-between gap-4">
              <dt className="text-foreground/60">Marquage</dt>
              <dd className="font-medium text-foreground">Cutterlab</dd>
            </div>
          ) : null}
        </dl>

        <div className="border-t border-border/60 pt-4">
          <div className="flex items-baseline justify-between gap-4">
            <span className="text-sm text-foreground/60">Estimation</span>
            <span className="text-lg font-semibold text-foreground">
              {canOrder ? `~ ${price} €` : "—"}
            </span>
          </div>
          <p className="mt-2 text-xs leading-relaxed text-foreground/50">
            Prix indicatif — confirmation après vérification de votre dessin.
          </p>
        </div>

        <button
          type="button"
          data-component="prepare-order-cta"
          disabled={!canOrder}
          onClick={onPrepareOrder}
          className="w-full rounded-button border border-accent-lime/50 bg-accent-lime px-6 py-4 text-sm font-semibold text-foreground shadow-elevated transition-all hover:border-accent-lime hover:bg-accent-lime-hover hover:shadow-[0_6px_20px_rgba(197,239,0,0.25)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-lime disabled:cursor-not-allowed disabled:border-border disabled:bg-background disabled:text-foreground/40 disabled:shadow-none"
        >
          Préparer ma commande →
        </button>

        {orderPrepared ? (
          <p
            data-order-prepared="true"
            className="rounded-button border border-accent-lime/30 bg-accent-lime/10 px-4 py-3 text-center text-sm leading-relaxed text-foreground"
            role="status"
          >
            Votre outil est prêt à être commandé. Le paiement sera disponible prochainement
            — nous vérifions d&apos;abord votre dessin.
          </p>
        ) : (
          <p className="text-center text-xs leading-relaxed text-foreground/50">
            Aucun paiement maintenant. Nous vérifions chaque dessin avant fabrication.
          </p>
        )}
      </div>
    </WorkshopSection>
  );
}
