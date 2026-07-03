import { createElement, type ElementType, type ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface MarketingContainerProps {
  children: ReactNode;
  className?: string;
  as?: ElementType;
}

/** Container éditorial — Home, Gallery, Shop. */
export function MarketingContainer({
  children,
  className = "",
  as: Component = "div",
}: MarketingContainerProps) {
  return createElement(
    Component,
    { className: cn(ds.marketingContainer, className) },
    children,
  );
}
