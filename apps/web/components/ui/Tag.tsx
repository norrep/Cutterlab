"use client";

import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface TagProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  children: ReactNode;
  selected?: boolean;
  disabled?: boolean;
  comingSoon?: boolean;
  className?: string;
}

export function Tag({
  children,
  selected = false,
  disabled = false,
  comingSoon = false,
  className = "",
  ...props
}: TagProps) {
  if (comingSoon || disabled) {
    return (
      <span
        data-component="tag"
        data-tag-state="coming-soon"
        className={cn(
          "rounded-button border border-dashed border-border/80 bg-background/80 px-4 py-2 text-sm text-foreground/55",
          className,
        )}
      >
        {children}
      </span>
    );
  }

  return (
    <button
      type="button"
      data-component="tag"
      data-tag-state={selected ? "selected" : "default"}
      className={cn(
        "rounded-button border px-4 py-2.5 text-sm font-medium",
        ds.transition,
        ds.focusRing,
        selected
          ? "border-accent-lime bg-accent-lime/15 text-foreground shadow-card"
          : "border-border bg-surface text-foreground hover:border-accent-lime/35",
        className,
      )}
      aria-pressed={selected}
      {...props}
    >
      {children}
    </button>
  );
}
