import type { ReactNode } from "react";

interface WorkshopSectionProps {
  step: number;
  title: string;
  description?: string;
  children: ReactNode;
}

export function WorkshopSection({ step, title, description, children }: WorkshopSectionProps) {
  return (
    <section
      data-component="workshop-section"
      data-workshop-step={step}
      className="space-y-4"
    >
      <header className="space-y-1">
        <p className="text-xs font-semibold uppercase tracking-wider text-accent-lime/80">
          Étape {step}
        </p>
        <h3 className="text-base font-semibold text-foreground">{title}</h3>
        {description ? (
          <p className="text-sm leading-relaxed text-foreground/55">{description}</p>
        ) : null}
      </header>
      {children}
    </section>
  );
}
