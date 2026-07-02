import { createElement, type ElementType, type ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface TitleProps {
  children: ReactNode;
  className?: string;
  as?: ElementType;
}

export function SectionTitle({ children, className = "", as: Component = "h2" }: TitleProps) {
  return createElement(Component, { className: cn(ds.text.sectionTitle, className) }, children);
}

export function CardTitle({ children, className = "", as: Component = "h3" }: TitleProps) {
  return createElement(Component, { className: cn(ds.text.cardTitle, className) }, children);
}

export function PanelTitle({ children, className = "", as: Component = "h2" }: TitleProps) {
  return createElement(Component, { className: cn(ds.text.panelTitle, className) }, children);
}
