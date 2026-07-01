"use client";

import { usePathname } from "next/navigation";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { WorkshopHeader } from "@/components/layout/WorkshopHeader";

export function HeaderSwitcher() {
  const pathname = usePathname();
  const isWorkshop = pathname.startsWith("/workshop");

  if (isWorkshop) {
    return <WorkshopHeader projectName="Feuille botanique" />;
  }

  return <SiteHeader />;
}
