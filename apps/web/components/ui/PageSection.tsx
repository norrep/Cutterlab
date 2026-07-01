import type { ReactNode } from "react";

type PageSectionTone = "default" | "surface" | "muted";

interface PageSectionProps {
  children: ReactNode;
  tone?: PageSectionTone;
  /** Extra vertical breathing room */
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
      className={`${toneClasses[tone]} ${spacious ? "py-24 md:py-32" : "py-16"} ${className}`}
    >
      <div className="mx-auto max-w-7xl px-6 md:px-10">{children}</div>
    </section>
  );
}
