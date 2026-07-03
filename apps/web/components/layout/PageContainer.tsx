import type { ElementType, ReactNode } from "react";
import { MarketingContainer } from "@/components/layout/MarketingContainer";

interface PageContainerProps {
  children: ReactNode;
  className?: string;
  as?: ElementType;
}

/** @deprecated Préférer MarketingContainer ou WorkspaceContainer. */
export function PageContainer({
  children,
  className = "",
  as: Component = "div",
}: PageContainerProps) {
  return (
    <MarketingContainer as={Component} className={className}>
      {children}
    </MarketingContainer>
  );
}
