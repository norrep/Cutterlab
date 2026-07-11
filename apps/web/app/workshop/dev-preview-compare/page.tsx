import { notFound } from "next/navigation";
import { PreviewSourceComparePage } from "@/features/workshop/dev/PreviewSourceComparePage";

export default function DevPreviewCompareRoute() {
  if (process.env.NODE_ENV !== "development") {
    notFound();
  }
  return <PreviewSourceComparePage />;
}
