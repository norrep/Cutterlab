import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

interface BadgeProps {
  children: ReactNode;
  className?: string;
}

export function Badge({ children, className = "" }: BadgeProps) {
  return (
    <span
      data-component="badge"
      className={cn(
        "inline-flex items-center rounded-full border border-foreground/15 bg-surface/95 px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-foreground/75 backdrop-blur-sm",
        className,
      )}
    >
      {children}
    </span>
  );
}
