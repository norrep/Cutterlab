import { notFound } from "next/navigation";
import { ProductionPreviewPage } from "@/features/workshop/dev/ProductionPreviewPage";

export default function DevProductionPreviewRoute() {
  if (process.env.NODE_ENV !== "development") {
    notFound();
  }
  return <ProductionPreviewPage />;
}
