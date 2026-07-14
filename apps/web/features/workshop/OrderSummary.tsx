"use client";

import { PrimaryButton } from "@/components/ui/Button";
import { estimateMockPriceEur } from "@/features/workshop/workshop-types";

export function OrderSummary() {
  const price = estimateMockPriceEur();

  return (
    <footer data-component="order-summary" className="space-y-3 border-t border-foreground/[0.06] pt-3">
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-sm text-foreground/70">Prix</span>
        <span className="text-xl font-semibold tabular-nums tracking-tight text-foreground">
          {price.toFixed(2).replace(".", ",")} €
        </span>
      </div>

      <PrimaryButton data-component="order-cta" fullWidth>
        Commander
      </PrimaryButton>
    </footer>
  );
}
