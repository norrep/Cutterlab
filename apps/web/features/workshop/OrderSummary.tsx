"use client";

import { PrimaryButton } from "@/components/ui/Button";
import { CardTitle } from "@/components/ui/Typography";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";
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
    <SurfaceCard
      data-component="order-summary"
      variant="inset"
      padding="md"
      className="space-y-5"
    >
      <CardTitle>Votre outil</CardTitle>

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
        <p className={ds.text.overline}>Inclus</p>
        <ul className="space-y-1.5 text-sm text-foreground/55">
          {INCLUDED_ITEMS.map((item) => (
            <li key={item} className="flex items-start gap-2">
              <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-accent-lime" />
              {item}
            </li>
          ))}
        </ul>
      </div>

      <div className={cn("space-y-3 border-t border-border/60 pt-5")}>
        <PrimaryButton data-component="order-cta" fullWidth>
          Commander cet outil →
        </PrimaryButton>
        <p className={cn(ds.text.caption, "text-center")}>
          Paiement après validation · Annulation possible
        </p>
      </div>
    </SurfaceCard>
  );
}
