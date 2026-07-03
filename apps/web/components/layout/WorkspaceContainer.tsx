import { createElement, type ElementType, type ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface WorkspaceContainerProps {
  children: ReactNode;
  className?: string;
  as?: ElementType;
}

/** Container Atelier — largeur fluide pour maximiser la preview. */
export function WorkspaceContainer({
  children,
  className = "",
  as: Component = "div",
}: WorkspaceContainerProps) {
  return createElement(
    Component,
    { className: cn(ds.workspaceContainer, className) },
    children,
  );
}
