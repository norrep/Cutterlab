import { PageContainer } from "@/components/layout/PageContainer";

export function ShopPlaceholder() {
  return (
    <PageContainer as="section" className="flex flex-1 flex-col py-16 md:py-24">
      <p className="mb-2 text-sm font-medium uppercase tracking-widest text-muted">
        Sprint 1 — placeholder
      </p>
      <h1 className="text-3xl font-semibold tracking-tight text-foreground">
        Boutique
      </h1>
      <p className="mt-4 max-w-xl text-muted">
        Aperçu catalogue — quatre produits mock au Sprint 2.
      </p>
      <div className="mt-12 grid gap-6 sm:grid-cols-2">
        {[1, 2, 3, 4].map((n) => (
          <div
            key={n}
            className="rounded-card border border-border bg-surface p-8 shadow-card"
          >
            <p className="font-medium text-foreground">Produit {n}</p>
            <p className="mt-2 text-sm text-muted">Placeholder</p>
          </div>
        ))}
      </div>
    </PageContainer>
  );
}
