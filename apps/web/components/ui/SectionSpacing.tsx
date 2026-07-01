import type { ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface SectionSpacingProps {
  children: ReactNode;
  className?: string;
  spacious?: boolean;
}

export function SectionSpacing({
  children,
  className = "",
  spacious = false,
}: SectionSpacingProps) {
  return (
    <div className={cn(spacious ? ds.spacing.sectionSpacious : ds.spacing.section, className)}>
      {children}
    </div>
  );
}
