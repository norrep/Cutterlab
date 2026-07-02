import { createElement, type ElementType, type ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface PageContainerProps {
  children: ReactNode;
  className?: string;
  as?: ElementType;
}

/** Grille unique du site — largeur, padding et alignement partagés. */
export function PageContainer({
  children,
  className = "",
  as: Component = "div",
}: PageContainerProps) {
  return createElement(Component, { className: cn(ds.pageContainer, className) }, children);
}
