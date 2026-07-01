import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

type SurfaceCardVariant = "surface" | "inset" | "accent";
type SurfaceCardPadding = "none" | "md" | "lg";

interface SurfaceCardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  variant?: SurfaceCardVariant;
  padding?: SurfaceCardPadding;
  interactive?: boolean;
  "data-component"?: string;
}

const variantClasses: Record<SurfaceCardVariant, string> = {
  surface: ds.card.base,
  inset: ds.card.inset,
  accent: cn(ds.card.base, "border-accent-lime/20 bg-accent-lime/[0.03]"),
};

const paddingClasses: Record<SurfaceCardPadding, string> = {
  none: "",
  md: ds.card.padding,
  lg: ds.card.paddingLg,
};

export function SurfaceCard({
  children,
  className = "",
  variant = "surface",
  padding = "md",
  interactive = false,
  "data-component": dataComponent = "surface-card",
  ...props
}: SurfaceCardProps) {
  return (
    <div
      data-component={dataComponent}
      {...props}
      className={cn(
        variantClasses[variant],
        paddingClasses[padding],
        ds.transition,
        interactive && ds.card.interactive,
        className,
      )}
    >
      {children}
    </div>
  );
}
