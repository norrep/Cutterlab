"use client";

import { PrimaryButton } from "@/components/ui/Button";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";
import { estimateMockPriceEur } from "@/features/workshop/workshop-types";

export function OrderSummary() {
  const price = estimateMockPriceEur();

  return (
    <footer data-component="order-summary" className="space-y-4 pt-2">
      <div className="space-y-1">
        <p className={ds.text.label}>Prix estimé</p>
        <p className="text-2xl font-semibold tracking-tight text-foreground">
          {price.toFixed(2).replace(".", ",")} €
        </p>
      </div>

      <PrimaryButton data-component="order-cta" fullWidth>
        Commander cet outil →
      </PrimaryButton>

      <p className={cn(ds.text.caption, "text-center")}>
        Paiement après validation · Annulation possible
      </p>
    </footer>
  );
}
