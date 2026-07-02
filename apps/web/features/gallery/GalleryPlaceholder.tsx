import { PageContainer } from "@/components/layout/PageContainer";

export function GalleryPlaceholder() {
  return (
    <PageContainer as="section" className="flex flex-1 flex-col py-16 md:py-24">
      <p className="mb-2 text-sm font-medium uppercase tracking-widest text-muted">
        Sprint 1 — placeholder
      </p>
      <h1 className="text-3xl font-semibold tracking-tight text-foreground">
        Gallery
      </h1>
      <p className="mt-4 max-w-xl text-muted">
        Pour les céramistes. Adopté bien au-delà. Contenu mock au Sprint 5.
      </p>
      <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {["Céramique", "Pâtisserie", "Pâte polymère"].map((label) => (
          <div
            key={label}
            className="rounded-card border border-border bg-surface p-8 shadow-card"
          >
            <p className="font-medium text-foreground">{label}</p>
            <p className="mt-2 text-sm text-muted">Exemple à venir</p>
          </div>
        ))}
      </div>
    </PageContainer>
  );
}
