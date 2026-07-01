import type { ReactNode } from "react";
import { Container } from "@/components/ui/Container";
import { SectionSpacing } from "@/components/ui/SectionSpacing";
import { cn } from "@/lib/cn";

type PageSectionTone = "default" | "surface" | "muted";

interface PageSectionProps {
  children: ReactNode;
  tone?: PageSectionTone;
  spacious?: boolean;
  className?: string;
  id?: string;
}

const toneClasses: Record<PageSectionTone, string> = {
  default: "bg-background",
  surface: "bg-surface border-t border-border",
  muted: "bg-background",
};

export function PageSection({
  children,
  tone = "default",
  spacious = true,
  className = "",
  id,
}: PageSectionProps) {
  return (
    <section
      id={id}
      data-component="page-section"
      className={cn(toneClasses[tone], className)}
    >
      <SectionSpacing spacious={spacious}>
        <Container>{children}</Container>
      </SectionSpacing>
    </section>
  );
}
