import type { ElementType, ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface TitleProps {
  children: ReactNode;
  className?: string;
  as?: ElementType;
}

export function SectionTitle({ children, className = "", as: Component = "h2" }: TitleProps) {
  return <Component className={cn(ds.text.sectionTitle, className)}>{children}</Component>;
}

export function CardTitle({ children, className = "", as: Component = "h3" }: TitleProps) {
  return <Component className={cn(ds.text.cardTitle, className)}>{children}</Component>;
}

export function PanelTitle({ children, className = "", as: Component = "h2" }: TitleProps) {
  return <Component className={cn(ds.text.panelTitle, className)}>{children}</Component>;
}
