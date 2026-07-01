import Link from "next/link";
import type { ReactNode } from "react";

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
      className={`group inline-flex items-center gap-2 rounded-button border border-accent-lime/50 bg-accent-lime/15 px-4 py-2.5 text-sm font-semibold text-foreground transition-all hover:border-accent-lime hover:bg-accent-lime/30 ${className}`}
    >
      {children}
      <span
        aria-hidden
        className="text-accent-lime transition-transform group-hover:translate-x-0.5"
      >
        →
      </span>
    </Link>
  );
}
