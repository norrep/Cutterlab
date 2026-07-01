import Link from "next/link";
import type { ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface CtaLinkProps {
  href: string;
  children: ReactNode;
  className?: string;
}

export function CtaLink({ href, children, className = "" }: CtaLinkProps) {
  return (
    <Link
      href={href}
      data-component="cta-link"
      className={cn(
        "group inline-flex items-center gap-2 rounded-button border border-border bg-surface px-4 py-2.5 text-sm font-semibold text-foreground",
        ds.transition,
        ds.focusRing,
        "hover:border-accent-lime/35 hover:bg-background",
        className,
      )}
    >
      {children}
      <span
        aria-hidden
        className="text-accent-lime transition-transform duration-200 group-hover:translate-x-0.5"
      >
        →
      </span>
    </Link>
  );
}
