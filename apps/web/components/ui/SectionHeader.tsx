import type { ReactNode } from "react";

interface SectionHeaderProps {
  title: ReactNode;
  action?: ReactNode;
  className?: string;
}

export function SectionHeader({ title, action, className = "" }: SectionHeaderProps) {
  return (
    <header
      data-component="section-header"
      className={`mb-12 flex flex-col gap-6 md:mb-16 md:flex-row md:items-end md:justify-between ${className}`}
    >
      <div className="max-w-2xl text-2xl font-semibold leading-snug tracking-tight text-foreground md:text-3xl md:leading-snug">
        {title}
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </header>
  );
}
