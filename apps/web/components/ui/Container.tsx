import type { ElementType, ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

type ContainerWidth = "default" | "wide";

interface ContainerProps {
  children: ReactNode;
  className?: string;
  width?: ContainerWidth;
  as?: ElementType;
}

const widthClasses: Record<ContainerWidth, string> = {
  default: ds.container,
  wide: ds.containerWide,
};

export function Container({
  children,
  className = "",
  width = "default",
  as: Component = "div",
}: ContainerProps) {
  return <Component className={cn(widthClasses[width], className)}>{children}</Component>;
}
