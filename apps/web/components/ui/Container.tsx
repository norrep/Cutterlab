import type { ElementType, ReactNode } from "react";
import { PageContainer } from "@/components/layout/PageContainer";

interface ContainerProps {
  children: ReactNode;
  className?: string;
  as?: ElementType;
}

/** @deprecated Préférer PageContainer — alias conservé pour compatibilité interne. */
export function Container({ children, className = "", as = "div" }: ContainerProps) {
  return (
    <PageContainer as={as} className={className}>
      {children}
    </PageContainer>
  );
}
