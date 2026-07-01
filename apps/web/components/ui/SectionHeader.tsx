import type { ReactNode } from "react";
import { SectionTitle } from "@/components/ui/Typography";
import { cn } from "@/lib/cn";

interface SectionHeaderProps {
  title: ReactNode;
  action?: ReactNode;
  className?: string;
}

export function SectionHeader({ title, action, className = "" }: SectionHeaderProps) {
  return (
    <header
      data-component="section-header"
      className={cn("mb-12 flex flex-col gap-6 md:mb-16 md:flex-row md:items-end md:justify-between", className)}
    >
      <div className="max-w-2xl">
        <SectionTitle>{title}</SectionTitle>
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </header>
  );
}
